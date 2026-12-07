from __future__ import annotations

import csv
import json
import os
import sys
import time
import psutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.backend.services.rag_loader import get_engine
from app.rag.retrievers import DenseRetriever, HybridRetriever


QUERIES = ROOT / "eval" / "queries.csv"
OUTPUT = ROOT / "eval" / "EXPERIMENTS.json"


def dev_rows():
    with QUERIES.open("r", encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle) if row["split"] == "dev" and row["query"].strip()]


def metrics(retriever, rows):
    top1 = 0
    mrr = 0.0
    paraphrase = 0
    paraphrase_total = 0
    latencies = []
    for row in rows:
        started = time.perf_counter()
        hits = retriever.search(row["query"], k=3)
        latencies.append((time.perf_counter() - started) * 1000)
        expected = row["expected_guide_id"]
        if not expected:
            continue
        ranked = [hit.guide_id for hit in hits]
        if ranked and ranked[0] == expected:
            top1 += 1
        for rank, guide_id in enumerate(ranked, start=1):
            if guide_id == expected:
                mrr += 1 / rank
                break
        if row["type"] == "paraphrase":
            paraphrase_total += 1
            if ranked and ranked[0] == expected:
                paraphrase += 1
    in_scope = sum(bool(row["expected_guide_id"]) for row in rows)
    return {
        "top1": top1 / in_scope if in_scope else 0.0,
        "mrr": mrr / in_scope if in_scope else 0.0,
        "paraphrase_top1": paraphrase / paraphrase_total if paraphrase_total else 0.0,
        "latency_p50_ms": sorted(latencies)[len(latencies) // 2] if latencies else 0.0,
    "latency_p95_ms": (sorted(latencies)[int(0.95 * (len(latencies) - 1))] if latencies else 0.0),
    }


def main():
    engine = get_engine()
    rows = dev_rows()
    candidates = [
        "BAAI/bge-small-en-v1.5",
        "BAAI/bge-base-en-v1.5",
        "BAAI/bge-large-en-v1.5",
    ]

    embedding_results = []
    for model_name in candidates:
        retriever = DenseRetriever(engine, model_name=model_name)
        values = metrics(retriever, rows)
        values["model"] = model_name
        embedding_results.append(values)

    embedding_results.sort(key=lambda item: (item["top1"], item["mrr"]), reverse=True)

    os.environ["AGGREGATION_MODE"] = "max_next2"
    os.environ["EMBEDDING_MODEL"] = "BAAI/bge-small-en-v1.5"

    aggregation_results = []
    for mode in ("max", "max_next2", "mean_top2", "softmax"):
        os.environ["AGGREGATION_MODE"] = mode
        retriever = HybridRetriever(engine)
        values = metrics(retriever, rows)
        values["mode"] = mode
        aggregation_results.append(values)

    os.environ["AGGREGATION_MODE"] = "max_next2"
    os.environ["EMBEDDING_MODEL"] = "BAAI/bge-small-en-v1.5"
    os.environ["RERANKER"] = "off"
    baseline = HybridRetriever(engine)
    reranker_off = metrics(baseline, rows)
    reranker_off["mode"] = "off"

    os.environ["RERANKER"] = "on"
    os.environ["RERANKER_MODEL"] = "Xenova/ms-marco-MiniLM-L-6-v2"
    reranker_on = HybridRetriever(engine)
    reranker_on_metrics = metrics(reranker_on, rows)
    reranker_on_metrics["mode"] = "on"
    reranker_on_metrics["reranker_model"] = os.environ["RERANKER_MODEL"]

    process = psutil.Process()
    profiles = {}
    for name, model_name in (
        ("fast", "BAAI/bge-small-en-v1.5"),
        ("quality", "BAAI/bge-large-en-v1.5"),
    ):
        started = time.perf_counter()
        DenseRetriever(engine, model_name=model_name)
        cold_start = time.perf_counter() - started
        resident_mb = process.memory_info().rss / (1024 * 1024)
        profiles[name] = {
            "embedding_model": model_name,
            "resident_mb": resident_mb,
            "cold_start_seconds": cold_start,
            "under_450_mb": resident_mb < 450,
        }

    result = {
        "embedding_models": embedding_results,
        "selected_embedding_model": embedding_results[0]["model"],
        "aggregation_grid_dev_mrr": sorted(aggregation_results, key=lambda item: item["mrr"], reverse=True),
        "reranker_dev": {"off": reranker_off, "on": reranker_on_metrics},
        "profiles": profiles,
    }
    OUTPUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
