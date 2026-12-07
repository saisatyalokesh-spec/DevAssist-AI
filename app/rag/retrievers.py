from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from app.rag.engine import DevAssistEngine
from app.rag.models import Chunk


CONFIG_PATH = Path(__file__).resolve().parent / "config.json"
if CONFIG_PATH.exists():
    _FROZEN_CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
else:
    _FROZEN_CONFIG = {
        "embedding_model": "BAAI/bge-small-en-v1.5",
        "aggregation": "max_next2",
        "reranker": False,
    }


@dataclass(frozen=True)
class ChunkHit:
    chunk_id: str
    section: str
    text: str
    score: float


@dataclass(frozen=True)
class Hit:
    guide_id: str
    score: float
    supporting_chunks: tuple[ChunkHit, ...] = ()


class Retriever(Protocol):
    def search(self, query: str, k: int) -> list[Hit]: ...


class TfidfRetriever:
    def __init__(self, engine: DevAssistEngine):
        self.engine = engine

    def search(self, query: str, k: int) -> list[Hit]:
        matches = self.engine.match(query, top_k=k)
        return [Hit(guide_id=guide.guide_id, score=score) for guide, score in matches]


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def get_chunks(engine: DevAssistEngine) -> list[Chunk]:
    chunks: list[Chunk] = []
    for guide in engine.guides:
        chunks.extend(guide.to_chunks())

    processed_dir = Path(__file__).resolve().parents[1] / "backend" / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    chunks_path = processed_dir / "chunks.jsonl"
    with chunks_path.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(json.dumps({
                "chunk_id": chunk.chunk_id,
                "guide_id": chunk.guide_id,
                "section": chunk.section,
                "text": chunk.text,
                "category": chunk.category,
                "team": chunk.team,
                "collection": chunk.collection,
                "order": chunk.order,
            }, ensure_ascii=False) + "\n")
    return chunks


def _aggregate_chunk_hits(chunks: list[Chunk], chunk_scores: list[tuple[Chunk, float]], k: int) -> list[Hit]:
    by_guide: dict[str, list[tuple[Chunk, float]]] = {}
    for chunk, score in chunk_scores:
        by_guide.setdefault(chunk.guide_id, []).append((chunk, score))

    hits = []
    for guide_id, guide_chunks in by_guide.items():
        ranked = sorted(guide_chunks, key=lambda item: item[1], reverse=True)
        scores = [score for _, score in ranked]
        aggregation = os.environ.get("AGGREGATION_MODE", _FROZEN_CONFIG.get("aggregation", "max_next2")).lower()
        if aggregation == "max":
            guide_score = scores[0]
        elif aggregation == "mean_top2":
            guide_score = float(np.mean(scores[:2]))
        elif aggregation == "softmax":
            weights = np.exp(np.asarray(scores[:3]) - max(scores[:3]))
            guide_score = float(np.dot(np.asarray(scores[:3]), weights) / weights.sum())
        else:
            guide_score = scores[0] + 0.1 * sum(scores[1:3])
        supporting = tuple(
            ChunkHit(chunk.chunk_id, chunk.section, chunk.text, score)
            for chunk, score in ranked[:3]
        )
        hits.append(Hit(guide_id=guide_id, score=float(guide_score), supporting_chunks=supporting))

    return sorted(hits, key=lambda hit: hit.score, reverse=True)[:k]


class Bm25Retriever:
    def __init__(self, engine: DevAssistEngine):
        from rank_bm25 import BM25Okapi

        self.chunks = get_chunks(engine)
        tokenized = [chunk.embed_text().lower().split() for chunk in self.chunks]
        self.model = BM25Okapi(tokenized)

    @staticmethod
    def _normalise(scores: np.ndarray) -> np.ndarray:
        minimum = float(scores.min()) if scores.size else 0.0
        maximum = float(scores.max()) if scores.size else 0.0
        if maximum <= minimum:
            return np.zeros_like(scores)
        return (scores - minimum) / (maximum - minimum)

    def search_chunk_scores(self, query: str) -> list[tuple[Chunk, float]]:
        scores = np.asarray(self.model.get_scores(query.lower().split()), dtype=float)
        normalised = self._normalise(scores) * 100.0
        ranked_indexes = np.argsort(normalised)[::-1]
        return [(self.chunks[index], float(normalised[index])) for index in ranked_indexes]

    def search(self, query: str, k: int) -> list[Hit]:
        chunk_scores = self.search_chunk_scores(query)
        return _aggregate_chunk_hits(self.chunks, chunk_scores, k)


class DenseRetriever:
    def __init__(self, engine: DevAssistEngine, model_name: str | None = None):
        self.model_name = model_name or os.environ.get("EMBEDDING_MODEL", _FROZEN_CONFIG["embedding_model"])
        self.chunks = get_chunks(engine)
        processed_dir = Path(__file__).resolve().parents[1] / "backend" / "data" / "processed"
        model_cache_key = text_hash(self.model_name)
        self.embeddings_path = processed_dir / f"chunk_embeddings_{model_cache_key}.npy"
        self.keys_path = processed_dir / f"chunk_embeddings_{model_cache_key}_keys.json"
        self._load_or_create_embeddings()

    def _load_or_create_embeddings(self) -> None:
        self.embedding_model = None
        chunk_text_hashes = [text_hash(chunk.embed_text()) for chunk in self.chunks]
        existing_embeddings: dict[str, np.ndarray] = {}

        if self.embeddings_path.exists() and self.keys_path.exists():
            try:
                keys = json.loads(self.keys_path.read_text(encoding="utf-8"))
                matrix = np.load(self.embeddings_path)
                if len(keys) == len(matrix):
                    existing_embeddings = {key: matrix[index] for index, key in enumerate(keys)}
            except (OSError, ValueError, json.JSONDecodeError):
                existing_embeddings = {}

        missing = [digest for digest in chunk_text_hashes if digest not in existing_embeddings]
        missing = list(dict.fromkeys(missing))

        if missing:
            from fastembed import TextEmbedding

            model = TextEmbedding(model_name=self.model_name)
            self.embedding_model = model
            missing_texts = {
                digest: chunk.embed_text()
                for chunk in self.chunks
                if (digest := text_hash(chunk.embed_text())) in missing
            }
            for digest, text in missing_texts.items():
                embedding = next(model.embed([text]))
                existing_embeddings[digest] = np.asarray(embedding, dtype=np.float32)

        if existing_embeddings:
            matrix = np.vstack([existing_embeddings[digest] for digest in chunk_text_hashes])
        else:
            matrix = np.zeros((len(self.chunks), 1), dtype=np.float32)

        np.save(self.embeddings_path, matrix)
        self.keys_path.write_text(json.dumps(chunk_text_hashes), encoding="utf-8")
        self.chunk_embeddings = matrix

        # Preload the configured embedding model even when cache entries are valid.
        if self.embedding_model is None:
            from fastembed import TextEmbedding
            self.embedding_model = TextEmbedding(model_name=self.model_name)

    def search_chunk_scores(self, query: str) -> list[tuple[Chunk, float]]:
        if not self.chunks:
            return []

        if self.embedding_model is None:
            from fastembed import TextEmbedding
            self.embedding_model = TextEmbedding(model_name=self.model_name)

        model = self.embedding_model
        query_text = (
            "Represent this sentence for searching relevant passages: " + query
            if "bge-small-en" in self.model_name.lower()
            else query
        )
        try:
            query_vector = np.asarray(next(model.query_embed([query_text])), dtype=np.float32)
        except AttributeError:
            query_vector = np.asarray(next(model.embed([query_text])), dtype=np.float32)

        norms = np.linalg.norm(self.chunk_embeddings, axis=1) * np.linalg.norm(query_vector)
        similarities = np.divide(
            self.chunk_embeddings @ query_vector,
            norms,
            out=np.zeros_like(norms),
            where=norms != 0,
        )
        scores = np.clip(similarities * 100.0, 0.0, 100.0)
        ranked_indexes = np.argsort(scores)[::-1]
        return [(self.chunks[index], float(scores[index])) for index in ranked_indexes]

    def search(self, query: str, k: int) -> list[Hit]:
        chunk_scores = self.search_chunk_scores(query)
        return _aggregate_chunk_hits(self.chunks, chunk_scores, k)


class HybridRetriever:
    def __init__(self, engine: DevAssistEngine, model_name: str | None = None):
        self.bm25 = Bm25Retriever(engine)
        self.dense = DenseRetriever(engine, model_name=model_name)

    @staticmethod
    def reciprocal_rank_fusion(ranked_lists: list[list[str]], k: int | None = None) -> dict[str, float]:
        if k is None:
            k = int(_FROZEN_CONFIG.get("rrf_k", 60))
        scores: dict[str, float] = {}
        for ranked in ranked_lists:
            for rank, item in enumerate(ranked, start=1):
                scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
        return scores

    def search(self, query: str, k: int) -> list[Hit]:
        bm25_chunk_scores = self.bm25.search_chunk_scores(query)
        dense_chunk_scores = self.dense.search_chunk_scores(query)

        bm25_chunks = [chunk.chunk_id for chunk, _ in bm25_chunk_scores[:20]]
        dense_chunks = [chunk.chunk_id for chunk, _ in dense_chunk_scores[:20]]
        fused_chunk_scores = self.reciprocal_rank_fusion([bm25_chunks, dense_chunks])

        chunk_by_id = {chunk.chunk_id: chunk for chunk in self.bm25.chunks}
        chunk_scores = [
            (chunk_by_id[chunk_id], rrf_score)
            for chunk_id, rrf_score in fused_chunk_scores.items()
            if chunk_id in chunk_by_id
        ]

        reranker_default = "on" if _FROZEN_CONFIG.get("reranker") else "off"
        if os.environ.get("RERANKER", reranker_default).lower() == "on":
            top_chunks = sorted(chunk_scores, key=lambda item: item[1], reverse=True)[:10]
            try:
                from fastembed.rerank.cross_encoder import TextCrossEncoder
                reranker = TextCrossEncoder(model_name=os.environ.get("RERANKER_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2"))
                reranked = list(reranker.rerank(query, [chunk.embed_text() for chunk, _ in top_chunks]))
                reranked_scores = []
                for index, score in enumerate(reranked):
                    reranked_scores.append((top_chunks[index][0], float(score)))
                chunk_scores = reranked_scores + [item for item in chunk_scores if item not in top_chunks]
            except (ImportError, AttributeError, Exception):
                pass
        return _aggregate_chunk_hits(self.bm25.chunks, chunk_scores, k)


def get_retriever(name: str | None, engine: DevAssistEngine, model_name: str | None = None) -> Retriever:
    name = name or _FROZEN_CONFIG.get("retriever", "tfidf")
    if name == "bm25":
        return Bm25Retriever(engine)
    if name == "dense":
        return DenseRetriever(engine)
    if name == "hybrid":
        return HybridRetriever(engine, model_name=model_name)
    return TfidfRetriever(engine)
