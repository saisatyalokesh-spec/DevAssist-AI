from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.backend.services.rag_loader import get_engine
from app.rag.calibration import fit_calibration, confidence_for, cross_fitted_oof_scores
from app.rag.retrievers import get_retriever
from eval.metrics import select_precision_threshold, wilson_interval


QUERIES = ROOT / "eval" / "queries.csv"
OUTPUT = ROOT / "eval" / "FINAL_COMPARISON.json"


def load_split(split: str) -> list[dict]:
    with QUERIES.open("r", encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle) if row["split"] == split and row["query"].strip()]


def evaluate(retriever, calibration, rows, tau):
    answered = 0
    answered_in_scope = 0
    correct_answered = 0
    clarify = 0
    no_match = 0
    oos_answered = 0
    ambiguous_answered = 0

    for row in rows:
        probability = confidence_for(retriever, row["query"], calibration)
        if probability >= tau:
            answered += 1
            if row["expected_guide_id"]:
                answered_in_scope += 1
                correct_answered += sum(
                    hit.guide_id == row["expected_guide_id"]
                    for hit in retriever.search(row["query"], k=1)
                )
            elif row["type"] == "out_of_scope":
                oos_answered += 1
            elif row["type"] == "short_ambiguous":
                ambiguous_answered += 1
        else:
            no_match += 1

    in_scope = [row for row in rows if row["expected_guide_id"]]
    oos = [row for row in rows if row["type"] == "out_of_scope"]
    ambiguous = [row for row in rows if row["type"] == "short_ambiguous"]
    answer_precision = correct_answered / answered if answered else 0.0
    top1 = sum(
        bool(retriever.search(row["query"], k=1) and retriever.search(row["query"], k=1)[0].guide_id == row["expected_guide_id"])
        for row in in_scope
    ) / len(in_scope) if in_scope else 0.0
    mrr = sum(
        next((1.0 / rank for rank, hit in enumerate(retriever.search(row["query"], k=5), start=1) if hit.guide_id == row["expected_guide_id"]), 0.0)
        for row in in_scope
    ) / len(in_scope) if in_scope else 0.0
    return {
        "tau": tau,
        "top1": top1,
        "mrr": mrr,
        "coverage": answered_in_scope / len(in_scope) if in_scope else 0.0,
        "answered_precision": answer_precision,
        "answered_precision_ci": wilson_interval(correct_answered, answered),
        "correct_answered": correct_answered,
        "answered_count": answered,
        "unnecessary_cllarify_proxy": clarify / len(in_scope) if in_scope else 0.0,
        "oos_not_answered": 1 - oos_answered / len(oos) if oos else 0.0,
        "ambiguous_not_answered": 1 - ambiguous_answered / len(ambiguous) if ambiguous else 0.0,
        "no_match_rate": no_match / len(rows) if rows else 0.0,
    }


def main():
    dev_rows = load_split("dev")
    test_rows = load_split("test")
    engine = get_engine()
    configurations = [
        ("tfidf", "tfidf", None),
        ("hybrid-small", "hybrid", "BAAI/bge-small-en-v1.5"),
        ("hybrid-large", "hybrid", "BAAI/bge-large-en-v1.5"),
    ]

    report = {"dev": [], "test": []}
    for name, retriever_name, model_name in configurations:
        retriever = get_retriever(retriever_name, engine, model_name=model_name)
        calibration = fit_calibration(retriever, dev_rows, name, ROOT / "app" / "rag" / "calibration.json")

        oof_scores = cross_fitted_oof_scores(retriever, dev_rows)

        for target in (0.90,):
            selected = select_precision_threshold(oof_scores, target)
            if not selected["reachable"]:
                dev_result = {"target": target, "reachable": False}
                test_result = {"target": target, "reachable": False}
            else:
                dev_result = evaluate(retriever, calibration, dev_rows, selected["tau"])
                dev_result.update({"target": target, "reachable": True})
                test_result = evaluate(retriever, calibration, test_rows, selected["tau"])
                test_result.update({"target": target, "reachable": True})
            report["dev"].append({"configuration": name, **dev_result})
            report["test"].append({"configuration": name, **test_result})

    OUTPUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
