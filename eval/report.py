from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "eval" / "results"
OUTPUT_MD = ROOT / "eval" / "RESULTS.md"
OUTPUT_PNG = ROOT / "eval" / "PR_CURVE.png"


def percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def main() -> None:
    result_files = sorted(RESULTS_DIR.glob("*.json"))
    lines = [
        "# Offline Retrieval Evaluation",
        "",
        "Generated from `eval/results/*.json`. Rows with an empty query are excluded.",
        "",
    ]

    table_rows = []
    sweep_points = []

    for result_file in result_files:
        with result_file.open("r", encoding="utf-8") as handle:
            result = json.load(handle)

        metrics = result["metrics"]
        table_rows.append(
            "| " + " | ".join([
                result_file.name,
                result["retriever"],
                result["split"],
                str(result["queries_evaluated"]),
                percent(metrics["top1"]),
                percent(metrics["top3"]),
                percent(metrics["recall5"]),
                f"{metrics['mrr']:.3f}",
                percent(metrics["out_of_scope_abstain_rate"]),
                percent(metrics["false_escalation_rate"]),
                percent(metrics["ambiguity_rate"]),
                f"{metrics['latency_p50_ms']:.2f}",
                f"{metrics['latency_p95_ms']:.2f}",
            ]) + " |"
        )
        sweep_points.append((result_file.stem, metrics["threshold_sweep"]))

    lines.extend([
        "| Result | Retriever | Split | Queries | Top-1 | Top-3 | Recall@5 | MRR | OOS abstain | False escalation | Ambiguity | p50 ms | p95 ms |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        *table_rows,
        "",
        "## Per-Type Breakdown",
        "",
    ])

    for result_file in result_files:
        with result_file.open("r", encoding="utf-8") as handle:
            result = json.load(handle)
        lines.append(f"### {result_file.name}")
        lines.extend([
            "",
            "| Type | Count | Top-1 | Top-3 | Recall@5 | MRR | False escalation | Abstain rate |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ])
        for query_type, values in sorted(result["metrics"]["per_type"].items()):
            lines.append(
                "| " + " | ".join([
                    query_type,
                    str(values["count"]),
                    percent(values["top1"]),
                    percent(values["top3"]),
                    percent(values["recall5"]),
                    f"{values['mrr']:.3f}",
                    percent(values["false_escalation_rate"]),
                    percent(values["abstain_rate"]),
                ]) + " |"
            )
        lines.append("")

    if sweep_points:
        fig, ax = plt.subplots(figsize=(8, 5))
        for label, sweep in sweep_points:
            recalls = [point["recall"] for point in sweep]
            precisions = [point["precision"] for point in sweep]
            ax.plot(recalls, precisions, marker=".", label=label)
        ax.set_xlabel("Abstain Recall")
        ax.set_ylabel("Abstain Precision")
        ax.set_title("Abstention Threshold PR Curve")
        ax.grid(True, alpha=0.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(OUTPUT_PNG, dpi=160)
        plt.close(fig)
        lines.extend(["## Abstention PR Curve", "", f"![PR curve](PR_CURVE.png)", ""])

    OUTPUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUTPUT_MD}")
    if sweep_points:
        print(f"Wrote {OUTPUT_PNG}")


if __name__ == "__main__":
    main()
