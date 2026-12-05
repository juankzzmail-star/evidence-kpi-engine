"""BM25 retrieval over chunks. Small and dependency-free on purpose."""

from __future__ import annotations

import math
import re
from collections import Counter

from .documents import Chunk

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.tokens = [tokenize(c.text) for c in chunks]
        self.avg_len = (sum(map(len, self.tokens)) / len(self.tokens)) if self.tokens else 0.0
        df: Counter[str] = Counter()
        for toks in self.tokens:
            df.update(set(toks))
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def score(self, query: str, idx: int) -> float:
        toks = self.tokens[idx]
        if not toks:
            return 0.0
        tf = Counter(toks)
        norm = self.k1 * (1 - self.b + self.b * len(toks) / (self.avg_len or 1))
        total = 0.0
        for term in tokenize(query):
            if term in tf:
                f = tf[term]
                total += self.idf.get(term, 0.0) * f * (self.k1 + 1) / (f + norm)
        return total

    def top(self, query: str, k: int = 4) -> list[Chunk]:
        ranked = sorted(range(len(self.chunks)), key=lambda i: self.score(query, i), reverse=True)
        return [self.chunks[i] for i in ranked[:k] if self.score(query, i) > 0]
