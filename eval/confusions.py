from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.backend.services.rag_loader import get_engine
from app.rag.retrievers import get_retriever


QUERIES = ROOT / "eval" / "queries.csv"
GUIDES = ROOT / "app" / "backend" / "data" / "processed" / "guides.json"
OUTPUT = ROOT / "eval" / "CONFUSIONS_dev.md"


def main() -> None:
    engine = get_engine()
    retriever = get_retriever("hybrid", engine)
    guide_map = {g.guide_id: g for g in engine.guides}

    with QUERIES.open("r", encoding="utf-8", newline="") as handle:
        dev_rows = [r for r in csv.DictReader(handle) if r["split"] == "dev" and r["query"].strip()]

    pairs = Counter()
    for row in dev_rows:
        expected = row["expected_guide_id"]
        if not expected:
            continue
        hits = retriever.search(row["query"], k=3)
        if hits and hits[0].guide_id != expected:
            pairs[(expected, hits[0].guide_id)] += 1

    guide_text = {
        guide.guide_id: " ".join([
            guide.title,
            guide.identifier,
            guide.problem,
            " ".join(guide.symptoms),
            " ".join(guide.causes),
            " ".join(guide.visual),
        ])
        for guide in engine.guides
    }
    ids = list(guide_text)
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    matrix = vectorizer.fit_transform([guide_text[guide_id] for guide_id in ids])
    similarities = cosine_similarity(matrix)

    similar_pairs = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            similar_pairs.append((float(similarities[i, j]), ids[i], ids[j]))
    similar_pairs.sort(reverse=True)

    lines = ["# Guide Confusion and Similarity Analysis (DEV)", "", "DEV-only retrieval confusions:"]
    for (expected, predicted), count in pairs.most_common(10):
        lines.append(f"- `{expected}` -> `{predicted}`: {count} dev errors")

    lines.extend(["", "Most similar guide pairs by guide text alone:"])
    for score, left, right in similar_pairs[:10]:
        lines.append(f"- `{left}` / `{right}`: {score:.3f}")

    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
