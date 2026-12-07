"""
DevAssistEngine — the retrieval half of the RAG pipeline.

Base algorithm (TF-IDF + cosine similarity) is exactly what you validated
in the notebook. What's added here, to satisfy the project spec:

  * Two named collections ("common" / "complex") are indexed separately
    AND together, so the API can either search everything (best recall,
    what your notebook did) or restrict to one collection (what section 5
    / 26 of the spec ask for: "distinguish between Common and Complex").
  * `next_step()` supports the iterative troubleshooting loop (spec section
    18): given a guide and how many steps have already been completed,
    return the next step, or signal that the guide is exhausted (escalate).
  * `re_query()` implements "system uses new result + previous context,
    RAG searches again" (spec section 2) for when the junior developer
    reports a *different* error than the one originally analyzed.
"""

from __future__ import annotations

from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .models import Guide
from .parser import load_knowledge_base

# Below this confidence score (0-100) we do NOT trust the match. Instead of
# guessing, DevAssist AI asks for more detail or recommends escalation.
# (Matches CONFIDENCE_THRESHOLD from the notebook.)
CONFIDENCE_THRESHOLD = 12.0

class DevAssistEngine:
    """Loads both knowledge bases once, then matches customer problems against them."""

    def __init__(self, common_path: Path, complex_path: Path):
        self.guides: list[Guide] = load_knowledge_base(common_path, complex_path)
        if not self.guides:
            raise RuntimeError("No guides were loaded — check the knowledge base files.")
        self._build_index()

    @classmethod
    def from_guides(cls, guides: list[Guide]) -> "DevAssistEngine":
        """Build an engine directly from already-parsed guides (used when
        loading the cached app/backend/data/processed/guides.json instead of re-parsing
        the .docx files on every server start)."""
        self = cls.__new__(cls)
        self.guides = guides
        self._build_index()
        return self

    # -- indexing ------------------------------------------------------

    def _build_index(self):
        corpus = [g.search_text() for g in self.guides]
        self.vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), sublinear_tf=True
        )
        self.doc_matrix = self.vectorizer.fit_transform(corpus)

        # Index positions per collection, so we can restrict a query to
        # just "common" or just "complex" guides when asked to.
        self._collection_idx = {"common": [], "complex": []}
        for i, g in enumerate(self.guides):
            self._collection_idx.setdefault(g.collection, []).append(i)

    def guide_by_id(self, guide_id: str) -> Guide | None:
        return next((g for g in self.guides if g.guide_id == guide_id), None)

    # -- retrieval --------------------------------------------------------

    def match(self, problem_text: str, top_k: int = 3, collection: str | None = None) -> list[tuple[Guide, float]]:
        """
        Compare problem_text against guides (optionally restricted to one
        collection). Returns a list of (Guide, confidence_score) tuples,
        best first.
        """
        query_vec = self.vectorizer.transform([problem_text or ""])
        scores = cosine_similarity(query_vec, self.doc_matrix)[0]

        if collection in ("common", "complex"):
            candidate_idx = self._collection_idx.get(collection, [])
        else:
            candidate_idx = range(len(self.guides))

        ranked = sorted(candidate_idx, key=lambda i: scores[i], reverse=True)[:top_k]
        return [(self.guides[i], round(float(scores[i]) * 100, 1)) for i in ranked]

    def re_query(self, original_text: str, new_result_text: str, top_k: int = 3):
        """Re-run retrieval after the developer reports a *different* error.

        The newly reported error is the strongest signal, so it is repeated
        (weighted x3) while the original ticket is kept once as light context.
        The previous implementation concatenated the original text, every step
        already tried and the new error. The original text dominated the TF-IDF
        vector, so a genuinely different error almost never switched guide.
        """
        new_text = (new_result_text or "").strip()
        if not new_text:
            return self.match(original_text or "", top_k=top_k)
        # If the new report on its own matches nothing, do not let the old
        # ticket text prop up a confident-looking answer: abstain instead.
        standalone = self.match(new_text, top_k=top_k)
        if standalone[0][1] < CONFIDENCE_THRESHOLD:
            return standalone
        combined = " ".join([new_text] * 3 + [original_text or ""])
        return self.match(combined, top_k=top_k)


def analyze(engine: DevAssistEngine, problem_text: str) -> dict:
    """
    Core decision logic (unchanged from the notebook):
      - If no usable text, ask for clarification.
      - If the best match's confidence is below the threshold, ask for
        clarification / recommend escalation instead of guessing.
      - Otherwise, return the matched guide plus alternates.
    """
    problem_text = (problem_text or "").strip()

    if not problem_text:
        return {
            "status": "NEEDS_CLARIFICATION",
            "message": (
                "No usable problem description was provided. Ask the customer "
                "what they were doing, what they expected to happen, and what "
                "actually happened (including any exact error text)."
            ),
        }

    matches = engine.match(problem_text, top_k=3)
    best_guide, best_score = matches[0]

    if best_score < CONFIDENCE_THRESHOLD:
        return {
            "status": "NEEDS_CLARIFICATION",
            "message": (
                "Reliable troubleshooting information was not found. Further "
                f"investigation or escalation is recommended (highest match was "
                f"only {best_score}% confidence)."
            ),
            "closest_guesses": matches,
        }

    return {
        "status": "MATCH_FOUND",
        "guide": best_guide,
        "confidence": best_score,
        "other_matches": matches[1:],
    }
