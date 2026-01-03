# backend/services/semantic_store.py
# [MOD] 基于 sentence-transformers 的本地语义检索存储（强制离线）
import os
import json
import numpy as np
from typing import List, Tuple
from sentence_transformers import SentenceTransformer

class SemanticStore:
    def __init__(
        self,
        # [MOD] 默认改为从环境变量读本地路径；若未设置再退回模型名
        model_path: str | None = None,
        path: str = "./semantic_store",
        device: str = "cpu",
    ):
        self.path = path
        os.makedirs(self.path, exist_ok=True)

        # [MOD] 强制离线，避免访问 huggingface.co
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"

        # [MOD] 从环境变量读取本地模型目录（建议你在 .env 里设置 BGE_MODEL_PATH）
        local_path = model_path or os.getenv("BGE_MODEL_PATH")
        if not local_path:
            # 兜底：你给出的实际下载目录
            # 注意：Windows 路径用 r"..." 或双反斜杠
            local_path = r"E:\Projects\models\bge-small-zh-v1.5\BAAI\bge-small-zh-v1___5"

        # [MOD] 关键点：local_files_only=True + 传本地目录；避免连网
        self.model = SentenceTransformer(
            local_path,
            trust_remote_code=True,
            device=device,
            local_files_only=True
        )

        self.texts: List[str] = []
        self.metadata: List[dict] = []  # 新增：存储元数据
        self.emb: np.ndarray | None = None
        self._load()

    def _save(self):
        with open(os.path.join(self.path, "texts.json"), "w", encoding="utf-8") as f:
            json.dump(self.texts, f, ensure_ascii=False)
        with open(os.path.join(self.path, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, ensure_ascii=False)
        if self.emb is not None:
            np.save(os.path.join(self.path, "embeddings.npy"), self.emb)

    def _load(self):
        try:
            texts_path = os.path.join(self.path, "texts.json")
            metadata_path = os.path.join(self.path, "metadata.json")
            embed_path = os.path.join(self.path, "embeddings.npy")
            if os.path.exists(texts_path) and os.path.exists(embed_path):
                with open(texts_path, "r", encoding="utf-8") as f:
                    self.texts = json.load(f)
                self.emb = np.load(embed_path)
                # 兼容旧数据：如果没有metadata文件，创建空列表
                if os.path.exists(metadata_path):
                    with open(metadata_path, "r", encoding="utf-8") as f:
                        self.metadata = json.load(f)
                else:
                    self.metadata = [{} for _ in self.texts]
        except Exception:
            self.texts, self.metadata, self.emb = [], [], None

    def _encode(self, texts: List[str]) -> np.ndarray:
        vec = self.model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            batch_size=64,
            show_progress_bar=False,
        )
        return vec.astype("float32")

    def add_texts(self, texts: List[str], metadata: List[dict] = None):
        """添加文本和对应的元数据"""
        new_vecs = self._encode(texts)
        if metadata is None:
            metadata = [{} for _ in texts]
        
        if self.emb is None or len(self.texts) == 0:
            self.emb = new_vecs
            self.texts = list(texts)
            self.metadata = list(metadata)
        else:
            self.emb = np.vstack([self.emb, new_vecs])
            self.texts.extend(texts)
            self.metadata.extend(metadata)
        self._save()

    def search(self, query: str, k: int = 5, user_id: int = None, topic: str = None) -> List[dict]:
        """搜索相似文本，返回文本、相似度和元数据"""
        if self.emb is None or len(self.texts) == 0:
            return []
        
        q = self._encode([query])  # (1, d)
        sims = (q @ self.emb.T)[0]  # 点积=余弦相似（已归一化）
        
        # 创建索引和相似度的配对
        candidates = [(i, float(sims[i])) for i in range(len(self.texts))]
        
        # 如果指定了用户ID或主题，进行过滤
        if user_id is not None or topic:
            filtered = []
            for i, sim in candidates:
                meta = self.metadata[i] if i < len(self.metadata) else {}
                # 检查用户ID和主题是否匹配
                if user_id is not None and meta.get('user_id') != user_id:
                    continue
                if topic and meta.get('topic') != topic:
                    continue
                filtered.append((i, sim))
            candidates = filtered
        
        # 按相似度排序并取前k个
        candidates.sort(key=lambda x: x[1], reverse=True)
        top_k = candidates[:k]
        
        # 构建返回结果
        results = []
        for i, sim in top_k:
            meta = self.metadata[i] if i < len(self.metadata) else {}
            results.append({
                'text': self.texts[i],
                'score': sim,
                'lecture_id': meta.get('lecture_id'),
                'topic': meta.get('topic'),
                'user_id': meta.get('user_id'),
                'created_at': meta.get('created_at')
            })
        
        return results
