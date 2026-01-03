from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer

class Embedder:
    _model = None

    @classmethod
    def load(cls):
        if cls._model is None:
            # 小型中文模型，速度快、RAM 占用低
            cls._model = SentenceTransformer('BAAI/bge-small-zh-v1.5')
        return cls._model

    @classmethod
    def encode(cls, texts: List[str]) -> List[List[float]]:
        model = cls.load()
        emb = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        return emb.astype("float32").tolist()

    @staticmethod
    def cosine(a: np.ndarray, b: np.ndarray) -> float:
        return float((a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
