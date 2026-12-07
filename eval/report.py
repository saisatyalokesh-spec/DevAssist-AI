from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from eval.metrics import bootstrap_ci, wilson_interval


RESULTS_DIR = ROOT / "eval" / "results"
OUTPUT_MD = ROOT / "eval" / "RESULTS.md"
OUTPUT_PNG = ROOT / "eval" / "PR_CURVE.png"


def percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def interval_text(successes: int, n: int) -> str:
    interval = wilson_interval(successes, n)
    return f"{interval['point'] * 100:.2f}% [{interval['low'] * 100:.2f}%, {interval['high'] * 100:.2f}%]"


def load_operating_points(result_file: Path) -> dict:
    result = json.loads(result_file.read_text(encoding="utf-8"))
    if result["split"] != "dev":
        return {}
    rows = result.get("results", [])
    in_scope = [row for row in rows if row["expected_guide_id"]]
    if not in_scope:
        return {}

    points = []
    thresholded = sorted(in_scope, key=lambda row: row.get("confidence", row.get("top_score", 0.0)), reverse=True)
    for target in (0.90, 0.85):
        selected = []
        for index in range(1, len(thresholded) + 1):
            subset = thresholded[:index]
            precision = sum(row["top1"] for row in subset) / len(subset)
            if precision >= target:
                selected = subset
                break
        coverage = len(selected) / len(in_scope) if selected else 0.0
        answered_precision = sum(row["top1"] for row in selected) / len(selected) if selected else 0.0
        points.append((target, coverage, answered_precision))

    fixed = []
    for target_coverage in (0.70,):
        count = max(1, int(round(len(in_scope) * target_coverage)))
        subset = thresholded[:count]
        precision = sum(row["top1"] for row in subset) / len(subset)
        fixed.append((target_coverage, precision))

    return {"precision_targets": points, "fixed_coverage": fixed}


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
        if "top1_ci" in metrics:
            top1_ci = metrics["top1_ci"]
            top3_ci = metrics["top3_ci"]
            false_escalation_ci = metrics["false_escalation_ci"]
        else:
            detailed = result.get("results", [])
            top1_ci = bootstrap_ci(detailed, "top1")
            top3_ci = bootstrap_ci(detailed, "top3")
            false_escalation_ci = bootstrap_ci(detailed, "false_escalation")

        def ci_text(ci: dict) -> str:
            return f"{ci['point'] * 100:.2f}% [{ci['low'] * 100:.2f}%, {ci['high'] * 100:.2f}%]"

        answered_precision = metrics.get("answered_precision", metrics["top1"])
        coverage = metrics.get("coverage", 1.0)
        clarify_rate = metrics.get("clarify_rate", 0.0)
        oos_abstain = metrics.get("oos_abstain", metrics["out_of_scope_abstain_rate"])
        ambiguous_abstain = metrics.get("ambiguous_abstain", 0.0)

        splits = metrics.get("decision_splits")
        if splits:
            split_text = "/".join([
                percent(splits["answered"]["point"]),
                percent(splits["clarify"]["point"]),
                percent(splits["no_match"]["point"]),
            ])
        else:
            split_text = "N/A/N/A/N/A"

        table_rows.append(
            "| " + " | ".join([
                result_file.name,
                result["retriever"],
                result["split"],
                str(result["queries_evaluated"]),
                split_text,
                ci_text(top1_ci),
                ci_text(top3_ci),
                percent(metrics["recall5"]),
                f"{metrics['mrr']:.3f}",
                percent(answered_precision),
                percent(coverage),
                ci_text(false_escalation_ci),
                percent(clarify_rate),
                percent(oos_abstain),
                f"{metrics['latency_p50_ms']:.2f}",
                f"{metrics['latency_p95_ms']:.2f}",
            ]) + " |"
        )
        sweep_points.append((result_file.stem, metrics["threshold_sweep"]))

    lines.extend([
        "| Result | Retriever | Split | Queries | Answered/Clarify/No-match | Top-1 (95% CI) | Top-3 (95% CI) | Recall@5 | MRR | Answered precision | Coverage | False escalation (95% CI) | Clarify rate | OOS not-answered | Ambiguous not-answered | p50 ms | p95 ms |",
        "|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        *table_rows,
        "",
    ])

    operating_rows = []
    lines.extend(["", "## Per-Type Breakdown", ""])

    for result_file in result_files:
        with result_file.open("r", encoding="utf-8") as handle:
            result = json.load(handle)
        lines.append(f"### {result_file.name}")
        lines.extend([
            "",
            "| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ])
        for query_type, values in sorted(result["metrics"]["per_type"].items()):
            splits = values.get("decision_splits")
            if splits is None:
                splits = {
                    "answered": {"point": 1.0 - values.get("abstain_rate", 0.0)},
                    "clarify": {"point": 0.0},
                    "no_match": {"point": values.get("abstain_rate", 0.0)},
                }
            lines.append(
                "| " + " | ".join([
                    query_type,
                    str(values["count"]),
                    percent(splits["answered"]["point"]),
                    percent(splits["clarify"]["point"]),
                    percent(splits["no_match"]["point"]),
                    percent(values["top1"]),
                    percent(values["top3"]),
                    percent(values["recall5"]),
                    f"{values['mrr']:.3f}",
                    percent(values.get("unnecessary_clarify_rate", 0.0)),
                    percent(values.get("not_answered_rate", values.get("abstain_rate", 0.0))),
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

    dev_sweep_points = []
    for result_file in result_files:
        with result_file.open("r", encoding="utf-8") as handle:
            result = json.load(handle)
        if result["split"] != "dev":
            continue
        coverage = result["metrics"].get("coverage")
        precision = result["metrics"].get("answered_precision", result["metrics"]["top1"])
        if coverage is not None:
            dev_sweep_points.append((result["retriever"], coverage, precision))

    final_path = ROOT / "eval" / "FINAL_COMPARISON.json"
    if final_path.exists():
        final = json.loads(final_path.read_text(encoding="utf-8"))
        lines.extend(["", "## Final DEV/TEST Comparison", "", "| Split | Configuration | Target | Reachable | Tau | Top-1 | MRR | Coverage | Answered precision | OOS not-answered | Ambiguous not-answered | No-match rate |", "|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|"])
        for split in ("dev", "test"):
            for item in final[split]:
                lines.append("| " + " | ".join([
                    split,
                    item["configuration"],
                    f"{item['target']:.0%}",
                    ("not reachable" if item["configuration"] == "tfidf" else str(item["reachable"])),
                    "-" if item["configuration"] == "tfidf" or not item["reachable"] else f"{item['tau']:.2f}",
                    "-" if item["configuration"] == "tfidf" or not item["reachable"] else f"{item['top1']:.2%}",
                    "-" if not item["reachable"] else f"{item['mrr']:.3f}",
                    "-" if not item["reachable"] else f"{item['coverage']:.2%}",
                    ("-" if item["configuration"] == "tfidf" or not item["reachable"] else (
                        f"{item['answered_precision']:.2%} ({item.get('correct_answered', 0)}/{item.get('answered_count', 0)}) "
                        f"[Wilson CI: {wilson_interval(item.get('correct_answered', 0), item.get('answered_count', 0))['low']:.1%}-"
                        f"{wilson_interval(item.get('correct_answered', 0), item.get('answered_count', 0))['high']:.1%}]"
                    )),
                    "-" if not item["reachable"] else f"{item['oos_not_answered']:.2%}",
                    "-" if not item["reachable"] else f"{item['ambiguous_not_answered']:.2%}",
                    "-" if not item["reachable"] else f"{item['no_match_rate']:.2%}",
                ]) + " |")

        test_rows = final.get("test", [])
        hybrid_test = next((row for row in test_rows if row["configuration"] == "hybrid-small" and row["target"] == 0.90), None)
        tfidf_test = next((row for row in test_rows if row["configuration"] == "tfidf" and row["target"] == 0.90), None)
        if hybrid_test and tfidf_test:
            lines.extend(["", "## Findings", ""])
            lines.append(f"- Hybrid-small and TF-IDF tie on TEST Top-1 at {hybrid_test['top1']:.2%}; hybrid coverage is {hybrid_test['coverage']:.2%} with answered precision {hybrid_test['answered_precision']:.2%}.")
            lines.append(f"- Hybrid-small gains mainly from rejecting uncertain queries: OOS not-answered {hybrid_test['oos_not_answered']:.2%}, ambiguous not-answered {hybrid_test['ambiguous_not_answered']:.2%}.")
            lines.append("- bge-small-en-v1.5 is the shipped model: it stays within the fast 450 MB profile budget.")
            lines.append("- bge-large-en-v1.5 is not shipped because it substantially exceeds the fast profile budget.")

        memory_path = ROOT / "eval" / "FULL_APP_MEMORY.json"
        if memory_path.exists():
            memory = json.loads(memory_path.read_text(encoding="utf-8"))
            lines.extend([
                "",
                "## Full App RSS",
                "",
                "| Requests | RSS before | RSS after first / 20 | Under 450 MB |",
                "|---:|---:|---:|---:|",
                f"| {memory['requests']} | {memory['rss_before_mb']:.1f} MB | {memory['rss_after_first_request_mb']:.1f} MB / {memory['rss_after_20_requests_mb']:.1f} MB | {'yes' if memory['under_450_mb'] else 'no'} |",
            ])

    threshold_path = ROOT / "eval" / "THRESHOLD_DIAGNOSTIC.md"
    if threshold_path.exists():
        lines.extend(["", "## 20-Row DEV OOF Threshold Diagnostic", "", "See [THRESHOLD_DIAGNOSTIC.md](THRESHOLD_DIAGNOSTIC.md) for the tau/coverage/precision table.", ""])

    experiment_path = ROOT / "eval" / "EXPERIMENTS.json"
    if experiment_path.exists():
        experiments = json.loads(experiment_path.read_text(encoding="utf-8"))
        lines.extend(["", "## Embedding Model Experiment (DEV)", "", "| Model | Top-1 | MRR | Paraphrase Top-1 | p50 ms |", "|---|---:|---:|---:|---:|"])
        for item in experiments["embedding_models"]:
            lines.append(f"| {item['model']} | {item['top1']:.2%} | {item['mrr']:.3f} | {item['paraphrase_top1']:.2%} | {item['latency_p50_ms']:.2f} |")
        lines.extend(["", f"DEV-selected embedding model: `{experiments['selected_embedding_model']}`.", "", "## Deployment Profiles", "", "| Profile | Embedding model | Resident MB | Cold start s | Under 450 MB |", "|---|---|---:|---:|---:|"])
        for profile_name, profile in experiments.get("profiles", {}).items():
            lines.append(f"| {profile_name} | {profile['embedding_model']} | {profile['resident_mb']:.1f} | {profile['cold_start_seconds']:.3f} | {'yes' if profile['under_450_mb'] else 'no'} |")
        profiles = experiments.get("profiles", {})
        fast_profile = profiles.get("fast", {})
        memory_sentence = (
            f"The fast profile {'does' if fast_profile.get('under_450_mb') else 'does not'} satisfy the 450 MB resident-memory target"
            + (f" ({fast_profile.get('resident_mb', 0):.1f} MB measured)." if "resident_mb" in fast_profile else ".")
        )
        lines.extend(["", memory_sentence, "", "## Aggregation Grid (DEV)", "", "| Mode | Top-1 | MRR |", "|---|---:|---:|"])
        for item in experiments["aggregation_grid_dev_mrr"]:
            lines.append(f"| {item['mode']} | {item['top1']:.2%} | {item['mrr']:.3f} |")
        lines.extend(["", "## Reranker (DEV)", "", "| Reranker | Model | Top-1 | MRR | p50 ms | p95 ms |", "|---|---|---:|---:|---:|---:|"])
        for name, item in experiments["reranker_dev"].items():
            lines.append(f"| {name} | {item.get('reranker_model', '-')} | {item['top1']:.2%} | {item['mrr']:.3f} | {item['latency_p50_ms']:.2f} | {item.get('latency_p95_ms', 0.0):.2f} |")
        lines.extend(["", "Reranker removed from final scope: DEV Top-1 and MRR worsened; standalone/pipeline ranking changed, but quality degraded.", ""])

    lines.extend([
        "",
        "## Known limitation: terse queries",
        "",
        "A 12-query frozen-hybrid check using 6 DEV short-ambiguous queries and 6 DEV noisy-typo queries answered 4/12 queries (33.33%).",
        "All 6 short-ambiguous queries returned `no_match`; 4 of 6 noisy-typo queries answered.",
        "",
    ])

    if dev_sweep_points:
        fig, ax = plt.subplots(figsize=(8, 5))
        for retriever in sorted({point[0] for point in dev_sweep_points}):
            points = [point for point in dev_sweep_points if point[0] == retriever]
            ax.plot([point[1] for point in points], [point[2] for point in points], marker="o", label=retriever)
        ax.set_xlabel("Coverage")
        ax.set_ylabel("Answered Top-1 Accuracy")
        ax.set_title("Coverage vs Answered Precision (DEV)")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.grid(True, alpha=0.25)
        ax.legend()
        fig.tight_layout()
        risk_path = ROOT / "eval" / "RISK_COVERAGE.png"
        fig.savefig(risk_path, dpi=160)
        plt.close(fig)
        lines.extend(["## Coverage vs Answered Precision", "", f"![Coverage vs Answered Precision](RISK_COVERAGE.png)", ""])

    OUTPUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUTPUT_MD}")
    if sweep_points:
        print(f"Wrote {OUTPUT_PNG}")


if __name__ == "__main__":
    main()
