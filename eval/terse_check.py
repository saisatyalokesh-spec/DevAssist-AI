from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.backend.services.live_retrieval import rank_query


QUERIES_PATH = ROOT / "eval" / "queries.csv"


def main() -> None:
    with QUERIES_PATH.open("r", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    selected = []
    for query_type in ("short_ambiguous", "noisy_typo"):
        matches = [
            row for row in rows
            if row["split"] == "dev" and row["type"] == query_type
        ]
        selected.extend(matches[:6])

    print("query_type,id,query,decision,confidence")
    answered = 0
    for row in selected:
        result = rank_query(row["query"], k=3)
        answered += result["decision"] == "answer"
        print(",".join([
            row["type"],
            row["id"],
            f'"{row["query"]}"',
            result["decision"],
            f'{result["confidence"]:.4f}',
        ]))

    fraction = answered / len(selected) if selected else 0.0
    print(f"answered_fraction={answered}/{len(selected)}={fraction:.4f}")


if __name__ == "__main__":
    main()
