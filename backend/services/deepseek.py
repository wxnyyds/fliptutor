# backend/services/deepseek.py
import os
import json
import requests
from typing import List, Tuple, Dict, Any  # [MOD] 新增 Dict, Any
from dotenv import load_dotenv
import time
import random
import re

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
CHAT_MODEL = os.getenv("DEEPSEEK_CHAT_MODEL", "deepseek-chat")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")  # 如有代理网关可替换

# [MOD] 注意：不在这里固定 headers，_post 内会按是否有 Key 决定是否携带 Authorization
BASE_HEADERS = {  # [MOD] 重命名
    "Content-Type": "application/json",
}

# ------------------ 兜底工具 ------------------

def _extract_keywords(text: str, k: int = 6) -> List[str]:
    """从讲解里提取一些关键词用于 fallback 问题模板。"""
    text = re.sub(r"[^\w\u4e00-\u9fa5\s]", " ", text or "")
    words = re.split(r"\s+|，|。|；|、|：", text)
    words = [w.strip() for w in words if w and len(w.strip()) >= 2]
    seen = set()
    uniq = []
    for w in words:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    return uniq[:k] if uniq else ["概念", "实现", "复杂度", "边界条件", "对比", "案例"]

def _fallback_questions(topic: str, lecture: str) -> Dict[str, Any]:
    """[MOD] DeepSeek 不可用或返回异常时的本地兜底追问。"""
    kws = _extract_keywords(lecture, 6)
    t = topic or "该主题"
    qs = [
        f"请用你自己的话给出“{t}”的严格定义，并指出适用的前置条件是什么？",
        f"若只考虑关键词 {kws[0]} / {kws[1]}，{t} 的核心流程有哪些步骤？每步的目的是什么？",
        f"在极端或边界条件下（例如输入规模很大/资源受限），{t} 的表现如何？",
        f"{t} 与相邻概念（如 {kws[2]} 或 {kws[3]}）有什么本质区别？请给出一个反例说明误区。",
        f"请分析 {t} 的时间与空间复杂度（或代价），并说明在哪些场景应优先使用/避免。",
    ]
    hints = [
        "优先讲清“是什么/为什么/怎么做”的层次。",
        "边界与反例能显著提高解释的说服力。",
        "注意和相近概念做对比：定义、目标、适用场景是否一致？",
    ]
    return {"questions": qs, "hints": hints}

def _fallback_rubric(raw_text: str = "") -> Dict[str, Any]:
    """[MOD] 评估环节的兜底返回结构，确保前端不崩。"""
    return {
        "score": 70,
        "errors": 0,
        "clarity_level": 3,
        "aspects": {"coverage": "", "accuracy": "", "clarity": "", "examples": ""},
        "missing_points": [],
        "suggestions": [raw_text[:500]] if raw_text else ["请补充细节与示例。"],
        "one_week_review_plan": ["第1-2天：回顾定义与边界", "第3-4天：练习一道综合题", "第5-7天：总结反例与对比"],
    }

# [MOD] 尝试从非严格输出中抓出 JSON（支持 ```json ... ```）
_JSON_BLOCK_RE = re.compile(r"```json\s*(\{.*?\})\s*```", re.S | re.I)  # [MOD]
def _extract_json(text: str) -> Dict[str, Any] | None:                   # [MOD]
    if not text:
        return None
    m = _JSON_BLOCK_RE.search(text)
    raw = m.group(1) if m else text.strip()
    try:
        j = json.loads(raw)
        return j if isinstance(j, dict) else None
    except Exception:
        return None

# ------------------ DeepSeek 客户端 ------------------

class DeepseekClient:
    @staticmethod
    def _post(url: str, payload: Dict[str, Any], max_retries: int = 2) -> Dict[str, Any]:
        """[MOD] 轻量重试；无 Key 时不附带 Authorization。"""
        last_exc = None
        for i in range(max_retries + 1):
            try:
                headers = dict(BASE_HEADERS)                           # [MOD]
                if DEEPSEEK_API_KEY:                                   # [MOD]
                    headers["Authorization"] = f"Bearer {DEEPSEEK_API_KEY}"
                resp = requests.post(url, headers=headers, data=json.dumps(payload), timeout=60)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                last_exc = e
                time.sleep(0.6 * (i + 1) + random.random() * 0.3)
        raise last_exc  # 抛给上层统一兜底

    @staticmethod
    def chat(system_prompt: str, user_prompt: str) -> str:
        url = f"{BASE_URL}/v1/chat/completions"
        payload = {
            "model": CHAT_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.4,
        }
        data = DeepseekClient._post(url, payload)  # [MOD] 走重试版本请求
        return data["choices"][0]["message"]["content"].strip()

    # [MOD] 新增：带 JSON 解析与兜底
    @staticmethod
    def chat_with_fallback(
        system_prompt: str,
        user_prompt: str,
        *,
        expect: str = "qa",   # "qa"：追问结构；"rubric"：评分结构
        topic: str = "",
        lecture: str = "",
    ) -> Dict[str, Any]:
        """
        期望 DeepSeek 返回 JSON；若非 JSON/报错：
        - expect="qa"    -> {"questions":[...], "hints":[...]}（无则本地生成）
        - expect="rubric"-> rubric JSON 外壳
        """
        # 没有 API Key 直接走兜底（课程/离线环境友好）
        if not DEEPSEEK_API_KEY:
            return _fallback_questions(topic, lecture) if expect == "qa" else _fallback_rubric()

        raw = ""
        try:
            raw = DeepseekClient.chat(system_prompt, user_prompt)
            # [MOD] 先尝试从 code fence / 纯文本中抓 JSON
            j = _extract_json(raw)                                     # [MOD]
            if isinstance(j, dict):
                return j
        except Exception as e:
            raw = f"[DeepSeek 调用异常] {e}"

        # [兜底 A] 从纯文本中抽“疑问句”
        if expect == "qa":
            lines = [l.strip() for l in (raw or "").splitlines() if l.strip()]
            qs = [l.lstrip("-•* 0123456789.").strip() for l in lines if ("?" in l or "？" in l)]
            if qs:
                return {"questions": qs[:5], "hints": [raw[:500]]}
            # [兜底 B] 本地模板
            return _fallback_questions(topic, lecture)

        # 评分期兜底
        return _fallback_rubric(raw)
