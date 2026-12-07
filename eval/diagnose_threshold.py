from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.backend.services.rag_loader import get_engine
from app.rag.calibration import fit_calibration, cross_fitted_oof_scores
from app.rag.retrievers import get_retriever


QUERIES = ROOT / "eval" / "queries.csv"


def main():
    with QUERIES.open("r", encoding="utf-8", newline="") as handle:
        dev_rows = [row for row in csv.DictReader(handle) if row["split"] == "dev" and row["query"].strip()]

    retriever = get_retriever("hybrid", get_engine(), model_name="BAAI/bge-small-en-v1.5")
    calibration = fit_calibration(retriever, dev_rows, "hybrid-small", ROOT / "app" / "rag" / "calibration.json")

    scores = cross_fitted_oof_scores(retriever, dev_rows)

    candidates = sorted({score["probability"] for score in scores})
    table = []
    for tau in candidates:
        answered = [score for score in scores if score["probability"] >= tau]
        if not answered:
            continue
        correct_answered = sum(score["correct"] and score["in_scope"] for score in answered)
        in_scope_count = sum(score["in_scope"] for score in scores)
        table.append((
            tau,
            len([score for score in answered if score["in_scope"]]) / in_scope_count if in_scope_count else 0.0,
            correct_answered / len(answered),
        ))

    print("tau\tcoverage\tanswered_precision")
    printed = table[::max(1, len(table) // 20)][:20]
    for tau, coverage, precision in printed:
        print(f"{tau:.4f}\t{coverage:.4f}\t{precision:.4f}")

    lines = ["# Hybrid-Small DEV OOF Threshold Diagnostic", "", "| Tau | Coverage | Answered Precision |", "|---:|---:|---:|"]
    for tau, coverage, precision in printed:
        lines.append(f"| {tau:.4f} | {coverage:.4%} | {precision:.4%} |")
    (ROOT / "eval" / "THRESHOLD_DIAGNOSTIC.md").write_text("\n".join(lines), encoding="utf-8")

    for target in (0.90, 0.85):
        qualifying = [(tau, coverage, precision) for tau, coverage, precision in table if precision >= target]
        if qualifying:
            tau, coverage, precision = min(qualifying, key=lambda item: item[0])
            print(f"target={target:.2f}\ttau={tau:.4f}\tcoverage={coverage:.4f}\tprecision={precision:.4f}")
        else:
            print(f"target={target:.2f}\tnot reachable")


if __name__ == "__main__":
    main()
