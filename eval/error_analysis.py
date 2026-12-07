from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.backend.services.rag_loader import get_engine
from app.rag.retrievers import get_retriever


QUERIES_PATH = ROOT / "eval" / "queries.csv"
GUIDES_PATH = ROOT / "app" / "backend" / "data" / "processed" / "guides.json"
OUTPUT_PATH = ROOT / "eval" / "ERRORS_dev.md"


def load_guides() -> dict[str, dict]:
    return {guide["guide_id"]: guide for guide in json.loads(GUIDES_PATH.read_text(encoding="utf-8"))}


def load_dev_rows() -> list[dict]:
    with QUERIES_PATH.open("r", encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle) if row["split"] == "dev" and row["query"].strip()]


def pattern_note(query_type: str) -> str:
    return {
        "clean": "Likely guide overlap or underspecified problem text.",
        "paraphrase": "Vocabulary gap: the query uses terms that differ from guide terminology.",
        "noisy_typo": "Typo/noise sensitivity or weak lexical normalization.",
        "short_ambiguous": "Short-query ambiguity or missing distinguishing symptoms.",
        "multi_symptom": "Multi-intent query or competing symptoms across guides.",
        "out_of_scope": "Out-of-domain query should be handled by abstention.",
    }.get(query_type, "No dominant pattern identified.")


def main() -> None:
    engine = get_engine()
    guides = load_guides()

    dev_rows = load_dev_rows()
    retrievers = [get_retriever(name, engine) for name in ("tfidf", "bm25", "dense", "hybrid")]
    ranked_retrievers = []
    for retriever_name, retriever in zip(("tfidf", "bm25", "dense", "hybrid"), retrievers):
        in_scope = [row for row in dev_rows if row["expected_guide_id"]]
        correct = sum(
            bool(retriever.search(row["query"], k=1)
                 and retriever.search(row["query"], k=1)[0].guide_id == row["expected_guide_id"])
            for row in in_scope
        )
        ranked_retrievers.append((correct / len(in_scope), retriever_name, retriever))

    _, retriever_name, retriever = max(ranked_retrievers, key=lambda item: item[0])

    errors = defaultdict(list)
    for row in dev_rows:
        expected = row["expected_guide_id"]
        if not expected:
            continue
        hits = retriever.search(row["query"], k=3)
        if hits and hits[0].guide_id == expected:
            continue
        errors[row["type"]].append((row, hits))

    lines = [
        "# DEV Error Analysis",
        "",
        f"Best DEV retriever: `{retriever_name}`.",
        "",
        "This file includes DEV misses only. It is not generated from TEST data.",
        "",
    ]

    for query_type in sorted(errors):
        entries = errors[query_type]
        lines.extend([
            f"## {query_type}",
            "",
            f"Pattern: {pattern_note(query_type)}",
            "",
        ])
        for row, hits in entries:
            expected = row["expected_guide_id"]
            expected_title = guides.get(expected, {}).get("title", "Unknown title")
            lines.append(f"### Query: {row['query']}")
            lines.append("")
            lines.append(f"- ID: `{row['id']}`")
            lines.append(f"- Expected: `{expected}` - {expected_title}")
            lines.append("- Top-3:")
            for rank, hit in enumerate(hits, start=1):
                title = guides.get(hit.guide_id, {}).get("title", "Unknown title")
                lines.append(f"  {rank}. `{hit.guide_id}` - {title} ({hit.score:.3f})")
            for hit in hits[:1]:
                for chunk in hit.supporting_chunks:
                    lines.append(f"- Matched chunk: `{chunk.chunk_id}` [{chunk.section}] {chunk.text}")
            lines.append("")

    if not errors:
        lines.extend(["## No DEV misses", "", "Every in-scope DEV query was ranked top-1 correctly."])

    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH} using DEV split only")


if __name__ == "__main__":
    main()
