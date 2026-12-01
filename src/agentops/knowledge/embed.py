import hashlib
import math
import re

import numpy as np

from agentops.core.config import settings

_TOKEN = re.compile(r"[a-z0-9]+")


def embed_text(text: str, dim: int | None = None) -> list[float]:
    """Deterministic hashed n-gram embedding for local/CI. Not a production semantic model."""
    dim = dim or settings.embedding_dimensions
    vec = np.zeros(dim, dtype=np.float32)
    tokens = _TOKEN.findall(text.lower())
    for i in range(len(tokens)):
        gram = tokens[i]
        h = int(hashlib.sha256(gram.encode()).hexdigest(), 16)
        vec[h % dim] += 1.0
        if i + 1 < len(tokens):
            big = tokens[i] + "_" + tokens[i + 1]
            h2 = int(hashlib.sha256(big.encode()).hexdigest(), 16)
            vec[h2 % dim] += 0.5
    n = float(np.linalg.norm(vec))
    if n > 0:
        vec /= n
    return vec.tolist()


def chunk_text(text: str, size: int = 800, overlap: int = 120) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks = []
    i = 0
    while i < len(text):
        chunks.append(text[i : i + size])
        i += max(1, size - overlap)
    return chunks


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
