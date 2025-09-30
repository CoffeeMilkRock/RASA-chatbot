from __future__ import annotations
from typing import List
import math
import hashlib


# Minimal, dependency-light embedding options. You can swap in sentence-transformers easily.


class MinHashEmbedder:
    def __init__(self, dim: int = 256):
        self.dim = dim


    def _hash(self, token: str) -> int:
        return int(hashlib.blake2b(token.encode("utf-8"), digest_size=8).hexdigest(), 16)


    def encode(self, text: str) -> List[float]:
        if not text:
            return [0.0] * self.dim 
        tokens = [t for t in text.lower().split() if t]
        vec = [0.0] * self.dim
        for tok in tokens:
            h = self._hash(tok)
            idx = h % self.dim
            vec[idx] += 1.0
        # l2 normalize
        norm = math.sqrt(sum(v*v for v in vec)) or 1.0
        return [v / norm for v in vec]


# Optional: real model (uncomment and add dependency: sentence-transformers)
# from sentence_transformers import SentenceTransformer
# class STEmbedder:
# def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
# self.model = SentenceTransformer(model_name)
# self.dim = self.model.get_sentence_embedding_dimension()
# def encode(self, text: str) -> List[float]:
# return self.model.encode(text).tolist()