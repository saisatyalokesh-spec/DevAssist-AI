from __future__ import annotations

from statistics import median


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * pct
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def top_k_accuracy(ranked_ids: list[str], expected_id: str, k: int) -> float:
    return float(expected_id in ranked_ids[:k])


def reciprocal_rank(ranked_ids: list[str], expected_id: str) -> float:
    for rank, guide_id in enumerate(ranked_ids, start=1):
        if guide_id == expected_id:
            return 1.0 / rank
    return 0.0


def ambiguity_rate(results: list[dict], threshold: float = 5.0) -> float:
    if not results:
        return 0.0
    ambiguous = sum(1 for row in results if row["margin"] < threshold)
    return ambiguous / len(results)


def threshold_sweep(rows: list[dict]) -> list[dict]:
    sweep = []
    for threshold in range(0, 61):
        predicted_abstain = []
        actual_abstain = []
        for row in rows:
            top_score = row["top_score"]
            predicted_abstain.append(top_score < threshold)
            actual_abstain.append(row["expected_guide_id"] == "")

        tp = sum(p and a for p, a in zip(predicted_abstain, actual_abstain))
        fp = sum(p and not a for p, a in zip(predicted_abstain, actual_abstain))
        fn = sum(not p and a for p, a in zip(predicted_abstain, actual_abstain))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        sweep.append({"threshold": threshold, "precision": precision, "recall": recall})
    return sweep


def summarize(results: list[dict], latencies_ms: list[float]) -> dict:
    in_scope = [row for row in results if row["expected_guide_id"]]
    out_of_scope = [row for row in results if not row["expected_guide_id"]]

    top1 = sum(row["top1"] for row in in_scope) / len(in_scope) if in_scope else 0.0
    top3 = sum(row["top3"] for row in in_scope) / len(in_scope) if in_scope else 0.0
    recall5 = sum(row["recall5"] for row in in_scope) / len(in_scope) if in_scope else 0.0
    mrr = sum(row["mrr"] for row in in_scope) / len(in_scope) if in_scope else 0.0

    false_escalation = (
        sum(row["abstained"] for row in in_scope) / len(in_scope)
        if in_scope
        else 0.0
    )
    abstain_rate = (
        sum(row["abstained"] for row in out_of_scope) / len(out_of_scope)
        if out_of_scope
        else 0.0
    )

    per_type = {}
    types = sorted({row["type"] for row in results})
    for query_type in types:
        subset = [row for row in results if row["type"] == query_type]
        scoped = [row for row in subset if row["expected_guide_id"]]
        oos = [row for row in subset if not row["expected_guide_id"]]
        per_type[query_type] = {
            "count": len(subset),
            "top1": sum(row["top1"] for row in scoped) / len(scoped) if scoped else 0.0,
            "top3": sum(row["top3"] for row in scoped) / len(scoped) if scoped else 0.0,
            "recall5": sum(row["recall5"] for row in scoped) / len(scoped) if scoped else 0.0,
            "mrr": sum(row["mrr"] for row in scoped) / len(scoped) if scoped else 0.0,
            "false_escalation_rate": sum(row["abstained"] for row in scoped) / len(scoped) if scoped else 0.0,
            "abstain_rate": sum(row["abstained"] for row in oos) / len(oos) if oos else 0.0,
        }

    return {
        "top1": top1,
        "top3": top3,
        "recall5": recall5,
        "mrr": mrr,
        "out_of_scope_abstain_rate": abstain_rate,
        "false_escalation_rate": false_escalation,
        "ambiguity_rate": ambiguity_rate(results),
        "latency_p50_ms": percentile(latencies_ms, 0.50),
        "latency_p95_ms": percentile(latencies_ms, 0.95),
        "per_type": per_type,
        "in_scope_count": len(in_scope),
        "out_of_scope_count": len(out_of_scope),
    }
