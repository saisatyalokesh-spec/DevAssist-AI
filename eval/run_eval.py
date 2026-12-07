from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.backend.services.rag_loader import get_engine
from app.rag.engine import CONFIDENCE_THRESHOLD
from app.rag.retrievers import TfidfRetriever
from eval.metrics import reciprocal_rank, summarize, threshold_sweep, top_k_accuracy


DEFAULT_QUERIES = ROOT / "eval" / "queries.csv"


def load_rows(path: Path, split: str) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [
            row
            for row in csv.DictReader(handle)
            if row["split"] == split
            and row["query"].strip()
        ]


def evaluate(retriever, rows: list[dict], threshold: float) -> tuple[dict, list[dict]]:
    detailed = []
    latencies_ms = []

    for row in rows:
        started = time.perf_counter()
        hits = retriever.search(row["query"], k=5)
        latencies_ms.append((time.perf_counter() - started) * 1000)

        ranked_ids = [hit.guide_id for hit in hits]
        top_score = hits[0].score if hits else 0.0
        second_score = hits[1].score if len(hits) > 1 else 0.0
        margin = top_score - second_score
        expected = row["expected_guide_id"]

        detailed.append(
            {
                "id": row["id"],
                "query_type": row["type"],
                "expected_guide_id": expected,
                "ranked_ids": ranked_ids,
                "top_score": top_score,
                "margin": margin,
                "abstained": top_score < threshold,
                "top1": top_k_accuracy(ranked_ids, expected, 1) if expected else 0.0,
                "top3": top_k_accuracy(ranked_ids, expected, 3) if expected else 0.0,
                "recall5": top_k_accuracy(ranked_ids, expected, 5) if expected else 0.0,
                "mrr": reciprocal_rank(ranked_ids, expected) if expected else 0.0,
                "type": row["type"],
            }
        )

    summary = summarize(detailed, latencies_ms)
    summary["threshold_sweep"] = threshold_sweep(detailed)
    summary["threshold"] = threshold
    return summary, detailed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--retriever", choices=["tfidf"], default="tfidf")
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--queries", default=str(DEFAULT_QUERIES))
    parser.add_argument("--threshold", type=float, default=CONFIDENCE_THRESHOLD)
    args = parser.parse_args()

    rows = load_rows(Path(args.queries), args.split)
    if not rows:
        raise SystemExit(
            f"No filled {args.split} queries found in {args.queries}. "
            "Add query text before running evaluation."
        )

    engine = get_engine()
    retriever = TfidfRetriever(engine)
    summary, detailed = evaluate(retriever, rows, args.threshold)

    output = {
        "retriever": args.retriever,
        "split": args.split,
        "queries_evaluated": len(rows),
        "metrics": summary,
        "threshold_sweep": summary["threshold_sweep"],
        "results": detailed,
    }

    output_path = Path(args.out)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(output, handle, indent=2)

    sweep = summary["threshold_sweep"]
    print(f"Evaluated {len(rows)} {args.split} queries -> {output_path}")
    for point in sweep:
        print(
            f"threshold={point['threshold']:2d} "
            f"precision={point['precision']:.3f} recall={point['recall']:.3f}"
        )


if __name__ == "__main__":
    main()
