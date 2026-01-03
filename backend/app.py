# backend/app.py
import os
import json
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .db import SessionLocal, LectureRecord, User
from .models import LectureIn, QAIn, RegisterIn, LoginIn
from .services.deepseek import DeepseekClient
from .services.semantic_store import SemanticStore
from .services.scoring import heuristic_score
from .prompts import SYSTEM_STUDENT_CHALLENGER, SYSTEM_FEEDBACK_RUBRIC
from .services.auth import hash_pw, verify_pw, make_token, parse_token

load_dotenv()

# 规范化读取
def _get_origins():
    raw = os.getenv("ALLOWED_ORIGINS", "")
    arr = [o.strip() for o in raw.split(",") if o.strip()]
    return arr

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
USE_COOKIE = os.getenv("AUTH_USE_COOKIE", "0") == "1"  # 生产建议 1
JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "72"))

# Cookie 模式下禁止使用 *
if USE_COOKIE and (not ALLOWED_ORIGINS or "*" in ALLOWED_ORIGINS):
    raise RuntimeError(
        "AUTH_USE_COOKIE=1 时，ALLOWED_ORIGINS 必须是明确来源（不能包含 *）。"
    )

print("[FlipTutor] USE_COOKIE =", USE_COOKIE)
print("[FlipTutor] ALLOWED_ORIGINS =", ALLOWED_ORIGINS)

app = FastAPI(title="FlipTutor API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != ['*'] else ["*"],
    allow_credentials=True,   # Cookie 模式需要
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer(auto_error=False)

VSTORE = SemanticStore(
    model_path=os.getenv("BGE_MODEL_PATH") or None,
    path=os.getenv("SEMANTIC_STORE_PATH", "./semantic_store"),
    device=os.getenv("SEM_DEVICE", "cpu"),
)

LOW_INFO_ANSWERS = {"1", "2", "3", "4", "5", "n/a", "na", "none", "?", ".", "-"}

def _coerce_int(value, default: int, min_val: int | None = None, max_val: int | None = None) -> int:
    try:
        iv = int(float(value))
    except (TypeError, ValueError):
        iv = default
    if min_val is not None:
        iv = max(min_val, iv)
    if max_val is not None:
        iv = min(max_val, iv)
    return iv

def _answer_stats(answers):
    cleaned = [(a or "").strip().lower() for a in answers]
    total = len(cleaned)
    nonempty = [a for a in cleaned if a]
    short_count = sum(1 for a in cleaned if len(a) < 8)
    very_short_count = sum(1 for a in cleaned if len(a) < 3)
    low_info_count = sum(1 for a in cleaned if a in LOW_INFO_ANSWERS)
    avg_len = (sum(len(a) for a in nonempty) / len(nonempty)) if nonempty else 0
    unique_ratio = (len(set(nonempty)) / len(nonempty)) if nonempty else 0
    short_ratio = (short_count / total) if total else 0
    return {
        "total": total,
        "short_count": short_count,
        "very_short_count": very_short_count,
        "low_info_count": low_info_count,
        "avg_len": avg_len,
        "unique_ratio": unique_ratio,
        "short_ratio": short_ratio,
    }

def _estimate_errors_from_stats(stats) -> int:
    errors = stats["short_count"] + stats["very_short_count"] + stats["low_info_count"]
    if stats["total"] >= 3 and stats["unique_ratio"] <= 0.4:
        errors += 2
    return min(10, errors)

def _estimate_clarity_from_stats(stats) -> int:
    if stats["total"] == 0:
        return 1
    if stats["short_ratio"] >= 0.7:
        return 1
    if stats["short_ratio"] >= 0.4:
        return 2
    avg_len = stats["avg_len"]
    if avg_len < 12:
        return 2
    if avg_len < 24:
        return 3
    if avg_len < 48:
        return 4
    return 5

def _estimate_missing_from_stats(stats) -> int:
    if stats["total"] == 0:
        return 0
    return min(stats["total"], stats["short_count"])

def set_auth_cookie(resp: JSONResponse, token: str):
    if not USE_COOKIE:
        return
    secure = os.getenv("COOKIE_SECURE", "0") == "1"  # 生产 https 建议 1
    resp.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=JWT_EXPIRE_HOURS * 60 * 60,  # 秒
    )

def get_current_user(
    request: Request,
    cred: HTTPAuthorizationCredentials = Depends(security)
):
    # 支持 Bearer 或 HttpOnly Cookie
    token = None
    if cred and cred.scheme.lower() == "bearer":
        token = cred.credentials
    else:
        token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(status_code=401, detail="未认证")

    payload = parse_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="无效或过期的凭证")

    return {"uid": payload["uid"], "uname": payload["uname"]}

# ------------------ Auth 路由 ------------------

@app.post("/auth/register")
def auth_register(body: RegisterIn):
    db = SessionLocal()
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")

    u = User(username=body.username, password_hash=hash_pw(body.password).decode("utf-8"))
    db.add(u); db.commit(); db.refresh(u)

    token = make_token(u.id, u.username)
    if USE_COOKIE:
        resp = JSONResponse({"user": {"id": u.id, "username": u.username}})
        set_auth_cookie(resp, token)
        return resp
    else:
        # [MOD] 统一编码返回（保持结构不变）
        return JSONResponse(content=jsonable_encoder({
            "token": token, "user": {"id": u.id, "username": u.username}
        }))

@app.post("/auth/login")
def auth_login(body: LoginIn):
    db = SessionLocal()
    u = db.query(User).filter(User.username == body.username).first()
    if not u or not verify_pw(body.password, u.password_hash.encode("utf-8")):
        raise HTTPException(status_code=400, detail="用户名或密码错误")

    token = make_token(u.id, u.username)
    if USE_COOKIE:
        resp = JSONResponse({"user": {"id": u.id, "username": u.username}})
        set_auth_cookie(resp, token)
        return resp
    else:
        # [MOD] 统一编码返回（保持结构不变）
        return JSONResponse(content=jsonable_encoder({
            "token": token, "user": {"id": u.id, "username": u.username}
        }))

@app.post("/auth/logout")
def auth_logout():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("access_token")
    return resp

@app.get("/topics/{user_id}")
def list_topics(user_id: int, user = Depends(get_current_user)):
    if user_id != user["uid"]:
        raise HTTPException(status_code=403, detail="无权限")
    db = SessionLocal()
    rows = db.query(LectureRecord.topic)\
             .filter(LectureRecord.user_id == user_id)\
             .distinct().all()
    topics = [t[0] for t in rows if t[0]]
    return JSONResponse(content=jsonable_encoder({"topics": topics}))

# ------------------ 业务路由（已加鉴权，并以服务端用户为准） ------------------

@app.post("/lecture/start")
def start_lecture(payload: LectureIn, user = Depends(get_current_user)):
    try:
        qa = DeepseekClient.chat_with_fallback(
            SYSTEM_STUDENT_CHALLENGER,
            f"主题: {payload.topic}\n学生讲解:\n{payload.lecture}\n请按JSON输出。",
            expect="qa", topic=payload.topic, lecture=payload.lecture
        )

        db = SessionLocal()
        rec = LectureRecord(
            user_id=user["uid"],                 # 不信任前端的 user_id
            topic=payload.topic,
            lecture_text=payload.lecture,
            ai_questions_json=json.dumps(qa, ensure_ascii=False),
        )
        db.add(rec); db.commit(); db.refresh(rec)

        # [MOD] 添加元数据到向量存储
        VSTORE.add_texts(
            [f"[{payload.topic}] {payload.lecture}"],
            metadata=[{
                'lecture_id': rec.id,
                'user_id': user["uid"],
                'topic': payload.topic,
                'created_at': rec.created_at.isoformat()
            }]
        )

        return JSONResponse(content=jsonable_encoder({
            "lecture_id": rec.id,
            "questions": qa.get("questions", [])[:5],
            "hints": qa.get("hints", [])[:5],
        }))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/lecture/answer")
def answer_questions(payload: QAIn, user = Depends(get_current_user)):
    try:
        db = SessionLocal()
        rec = db.query(LectureRecord).filter(LectureRecord.id == payload.lecture_id).first()
        if not rec or rec.user_id != user["uid"]:
            raise HTTPException(status_code=404, detail="Lecture not found")

        questions = json.loads(rec.ai_questions_json).get("questions", [])
        paired = "\n".join([
            f"Q{i+1}: {q}\nA{i+1}: {payload.answers[i] if i < len(payload.answers) else ''}"
            for i, q in enumerate(questions)
        ])

        j = DeepseekClient.chat_with_fallback(
            SYSTEM_FEEDBACK_RUBRIC,
            f"主题: {rec.topic}\n学生讲解:\n{rec.lecture_text}\n问答对:\n{paired}\n请严格输出JSON。",
            expect="rubric"
        )

        missing_points = j.get("missing_points", [])
        if not isinstance(missing_points, list):
            missing_points = []

        stats = _answer_stats(payload.answers)
        rule_errors = _estimate_errors_from_stats(stats)
        rule_clarity = _estimate_clarity_from_stats(stats)
        rule_missing = _estimate_missing_from_stats(stats)

        model_errors = _coerce_int(
            j.get("errors"),
            default=rule_errors,
            min_val=0,
            max_val=10
        )
        model_clarity = _coerce_int(
            j.get("clarity_level"),
            default=rule_clarity,
            min_val=1,
            max_val=5
        )

        errors = max(model_errors, rule_errors)
        clarity_level = min(model_clarity, rule_clarity)
        j["errors"] = errors
        j["clarity_level"] = clarity_level

        coverage_missing = max(len(missing_points), rule_missing)
        ai_score = _coerce_int(j.get("score"), default=70, min_val=0, max_val=100)
        low_quality = stats["total"] >= 3 and (
            stats["short_ratio"] >= 0.6 or stats["unique_ratio"] <= 0.4
        )
        if low_quality:
            ai_score = min(ai_score, 40)
        j["score"] = ai_score

        hscore = heuristic_score(
            coverage_missing=coverage_missing,
            errors=errors,
            clarity_level=clarity_level
        )
        ai_weight = 0.4 if low_quality else 0.7
        final_score = ai_weight * float(ai_score) + (1 - ai_weight) * float(hscore)  # [MOD] 显式 float

        rec.ai_feedback_json = json.dumps(j, ensure_ascii=False)
        rec.score = float(final_score)
        db.commit()
        return JSONResponse(content=jsonable_encoder({
            "score": final_score,
            "feedback": j
        }))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/review/similar")
def review_similar(q: str, k: int = 5, user_id: int = None, topic: str = None, user = Depends(get_current_user)):
    try:
        # 使用当前登录用户的ID，如果没传user_id参数
        search_user_id = user_id if user_id is not None else user["uid"]
        
        # 调用优化后的搜索方法
        results = VSTORE.search(q, k=k, user_id=search_user_id, topic=topic)
        
        # 结果已经是字典格式，直接返回
        return JSONResponse(content=jsonable_encoder({"matches": results}))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/records/{user_id}")
def list_records(user_id: int, user = Depends(get_current_user)):
    if user_id != user["uid"]:
        raise HTTPException(status_code=403, detail="无权限")
    db = SessionLocal()
    rows = db.query(LectureRecord).filter(LectureRecord.user_id == user_id)\
        .order_by(LectureRecord.created_at.desc()).all()
    out = [{
        "id": r.id,
        "topic": r.topic,
        "score": float(r.score) if r.score is not None else 0.0,  # [MOD] 显式 float
        "created_at": r.created_at.isoformat()
    } for r in rows]
    return JSONResponse(content=jsonable_encoder({"records": out}))  # [MOD]

@app.get("/record/{rid}")
def get_record(rid: int, user = Depends(get_current_user)):
    db = SessionLocal()
    r = db.query(LectureRecord).filter(LectureRecord.id == rid).first()
    if not r or r.user_id != user["uid"]:
        raise HTTPException(status_code=404, detail="Not found")
    
    payload = {  
        "id": r.id,
        "user_id": r.user_id,
        "topic": r.topic,
        "lecture": r.lecture_text,
        "questions": json.loads(r.ai_questions_json).get("questions", []),
        "feedback": json.loads(r.ai_feedback_json) if r.ai_feedback_json else None,
        "score": float(r.score) if r.score is not None else 0.0,  # [MOD] 显式 float
        "created_at": r.created_at.isoformat(),
    }
    return JSONResponse(content=jsonable_encoder(payload))  # [MOD]
