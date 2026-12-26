from __future__ import annotations

import hashlib
import math
import re
from functools import lru_cache

from app.core.config import get_settings

VECTOR_DIM = 384
_TOKEN_RE = re.compile(r"[a-zA-Z0-9+#.]{2,}")


def _hash_embed(text: str, dim: int = VECTOR_DIM) -> list[float]:
    """Deterministic local feature-hash embedding (zero paid API keys, no ML wheels required)."""
    vec = [0.0] * dim
    tokens = _TOKEN_RE.findall((text or "").lower())
    if not tokens:
        return vec

    # Include unigrams and bigrams for lightweight semantic phrasing capture
    features = list(tokens)
    for i in range(len(tokens) - 1):
        features.append(f"{tokens[i]}_{tokens[i + 1]}")

    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        weight = 1.4 if "_" in feat else 1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


@lru_cache(maxsize=1)
def _load_sentence_transformer():
    from sentence_transformers import SentenceTransformer  # type: ignore

    return SentenceTransformer("all-MiniLM-L6-v2")


class EmbeddingService:
    """Configurable embedding service (deterministic local hash vector or Sentence Transformers)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def model_name(self) -> str:
        if self.settings.embedding_provider == "sentence_transformers":
            try:
                _load_sentence_transformer()
                return "all-MiniLM-L6-v2"
            except Exception:
                return "mock-hash-384-fallback"
        return "mock-hash-384"

    def embed(self, text: str) -> list[float]:
        if self.settings.embedding_provider == "sentence_transformers":
            try:
                model = _load_sentence_transformer()
                vec = model.encode(text or "", normalize_embeddings=True)
                return [round(float(x), 6) for x in vec.tolist()]
            except Exception:
                return _hash_embed(text)
        return _hash_embed(text)


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity clamped to [0.0, 1.0]."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    raw = dot / (norm_a * norm_b)
    return max(0.0, min(1.0, raw))


embedding_service = EmbeddingService()
