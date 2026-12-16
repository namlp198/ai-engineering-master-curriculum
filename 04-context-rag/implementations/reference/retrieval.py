"""Vector, BM25, hybrid RRF, rerank; lọc ACL trước khi chấm điểm (LAB-04-02)."""

import hashlib
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence
from typing import Protocol

import httpx
import numpy as np
from documents import Chunk, visible

_TOKEN = re.compile(r"0x[0-9a-f]+|\w+", re.IGNORECASE)
_IDENTIFIER = re.compile(
    r"\b(?:0x[0-9A-Fa-f]+|[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+|[A-Z]{2,}\d+[A-Z0-9]*|[a-z]+(?:_[a-z0-9]+)+)\b"
)
_VERSION = re.compile(r"(?:\bv|phiên bản |version )(\d+(?:\.\d+)*)", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    """Giữ nguyên mã định danh, đồng thời thêm các phần tách theo gạch dưới."""
    tokens = []
    for token in _TOKEN.findall(unicodedata.normalize("NFC", text).casefold()):
        tokens.append(token)
        if "_" in token:
            tokens.extend(p for p in token.split("_") if p)
    return tokens


def identifiers(text: str) -> set[str]:
    return {m.casefold() for m in _IDENTIFIER.findall(text)}


class Embedder(Protocol):
    def embed(self, texts: Sequence[str]) -> np.ndarray: ...


class HashingEmbedder:
    """Băm trigram ký tự. CHỈ để test chạy không cần model: nó không hiểu ngữ nghĩa."""

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim))
        for row, text in enumerate(texts):
            normal = " ".join(tokenize(text))
            for i in range(len(normal) - 2):
                digest = hashlib.blake2b(normal[i : i + 3].encode(), digest_size=4).digest()
                out[row, int.from_bytes(digest) % self.dim] += 1
        return out


class HttpEmbedder:
    """Endpoint /embeddings kiểu OpenAI (Ollama, vLLM, llama.cpp...)."""

    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:11434/v1",
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.model = model
        self.http = httpx.Client(base_url=base_url, transport=transport, timeout=120.0)

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        response = self.http.post("embeddings", json={"model": self.model, "input": list(texts)})
        response.raise_for_status()
        data = sorted(response.json()["data"], key=lambda d: d["index"])
        if len(data) != len(texts):
            raise ValueError("số vector trả về không khớp số đoạn")
        return np.array([d["embedding"] for d in data], dtype=float)


class Reranker(Protocol):
    def score(self, query: str, texts: Sequence[str]) -> list[float]: ...


class BM25:
    def __init__(self, docs: Sequence[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.counts = [Counter(d) for d in docs]
        self.lengths = [len(d) for d in docs]
        self.average = sum(self.lengths) / len(docs) if docs else 0.0
        df = Counter(term for counts in self.counts for term in counts)
        self.idf = {t: math.log(1 + (len(docs) - n + 0.5) / (n + 0.5)) for t, n in df.items()}

    def score(self, query: list[str], index: int) -> float:
        counts = self.counts[index]
        norm = self.k1 * (1 - self.b + self.b * self.lengths[index] / (self.average or 1))
        return sum(
            self.idf[t] * counts[t] * (self.k1 + 1) / (counts[t] + norm)
            for t in set(query)
            if t in counts
        )


def rrf(rankings: Sequence[Sequence[str]], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1 / (k + rank)
    return sorted(scores, key=lambda i: (-scores[i], i))


CONFIGS = ("vector", "bm25", "hybrid", "hybrid_rerank")


class Retriever:
    def __init__(
        self,
        chunks: Sequence[Chunk],
        embedder: Embedder,
        config: str = "hybrid",
        reranker: Reranker | None = None,
        contextual_headers: bool = True,
    ) -> None:
        if config not in CONFIGS:
            raise ValueError(f"config không biết: {config}")
        if config == "hybrid_rerank" and reranker is None:
            raise ValueError("hybrid_rerank cần reranker")
        self.chunks = list(chunks)
        self.by_id = {c.id: c for c in self.chunks}
        self.config, self.reranker, self.embedder = config, reranker, embedder
        self.texts = [f"{c.header}\n{c.text}" if contextual_headers else c.text for c in chunks]
        self.bm25 = BM25([tokenize(t) for t in self.texts])
        vectors = embedder.embed(self.texts)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        self.vectors = vectors / np.where(norms == 0, 1, norms)

    def search(
        self,
        query: str,
        k: int = 5,
        groups: frozenset[str] = frozenset(),
        version: str | None = None,
        pool: int = 30,
    ) -> list[Chunk]:
        """ACL lọc ở đây, trước mọi phép chấm điểm, rerank hay mở rộng."""
        # Câu so sánh có thể nêu nhiều phiên bản: giữ tất cả các phiên bản được nêu.
        wanted_versions = {version} if version else set(_VERSION.findall(query))
        allowed_ids = {c.id for c in visible(self.chunks, groups)}
        # Với tài liệu CÓ phiên bản được nêu, bỏ các phiên bản khác của nó.
        has_version = {
            c.doc_id for c in self.chunks if c.id in allowed_ids and c.version in wanted_versions
        }
        allowed = [
            i
            for i, c in enumerate(self.chunks)
            if c.id in allowed_ids and (c.doc_id not in has_version or c.version in wanted_versions)
        ]
        rankings = []
        if self.config != "bm25":
            vector = self.embedder.embed([query])[0]
            vector = vector / (np.linalg.norm(vector) or 1)
            similarity = self.vectors[allowed] @ vector
            order = np.argsort(-similarity, kind="stable")
            rankings.append([self.chunks[allowed[i]].id for i in order[:pool]])
        if self.config != "vector":
            terms = tokenize(query)
            scored = [(self.bm25.score(terms, i), i) for i in allowed]
            scored = sorted((s for s in scored if s[0] > 0), key=lambda s: (-s[0], s[1]))
            rankings.append([self.chunks[i].id for _, i in scored[:pool]])
            wanted = identifiers(query)
            if wanted:  # khớp chính xác mã định danh được thêm một phiếu trong RRF
                exact = [(len(wanted & set(tokenize(self.texts[i]))), i) for i in allowed]
                exact = sorted((e for e in exact if e[0]), key=lambda e: (-e[0], e[1]))
                rankings.append([self.chunks[i].id for _, i in exact[:pool]])
        ids = rrf(rankings)
        if self.config == "hybrid_rerank" and self.reranker is not None:
            candidates = ids[:pool]
            texts = [f"{self.by_id[i].header}\n{self.by_id[i].text}" for i in candidates]
            scores = self.reranker.score(query, texts)
            ids = [i for _, i in sorted(zip(scores, candidates, strict=True), key=lambda p: -p[0])]
        return [self.by_id[i] for i in ids[:k]]

    def expand(
        self, hits: Sequence[Chunk], groups: frozenset[str] = frozenset(), max_chars: int = 12_000
    ) -> list[Chunk]:
        """Dòng bảng -> cả bảng; thêm errata đính chính; dừng ở ngân sách ký tự."""
        allowed = {c.id: c for c in visible(self.chunks, groups)}
        out: dict[str, Chunk] = {}
        used = 0

        def add(chunk_id: str) -> None:
            nonlocal used
            chunk = allowed.get(chunk_id)
            if chunk and chunk_id not in out and used + len(chunk.text) <= max_chars:
                out[chunk_id] = chunk
                used += len(chunk.text)

        for hit in hits:
            chunk_id = hit.parent_id or hit.id
            add(chunk_id)
            chunk = allowed.get(chunk_id)
            if chunk is None:
                continue
            targets = {f"{chunk.doc_id}@{chunk.version}/{part}" for part in chunk.section}
            for other in allowed.values():
                if other.corrects in targets:
                    add(other.id)
        return list(out.values())
