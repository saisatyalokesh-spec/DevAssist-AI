from dataclasses import dataclass
from typing import Protocol

from app.rag.engine import DevAssistEngine


@dataclass(frozen=True)
class Hit:
    guide_id: str
    score: float


class Retriever(Protocol):
    def search(self, query: str, k: int) -> list[Hit]: ...


class TfidfRetriever:
    def __init__(self, engine: DevAssistEngine):
        self.engine = engine

    def search(self, query: str, k: int) -> list[Hit]:
        matches = self.engine.match(query, top_k=k)
        return [Hit(guide_id=guide.guide_id, score=score) for guide, score in matches]
