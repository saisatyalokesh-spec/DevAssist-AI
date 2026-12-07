from __future__ import annotations

import math
import random


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * pct
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def select_precision_threshold(scores: list[dict], target_precision: float) -> dict:
    """Select the smallest tau reaching target precision using ALL DEV rows.

    Each score row has `probability`, `correct`, and `in_scope`. An answered
    out-of-scope or ambiguous row is counted as incorrect.
    """
    if not scores:
        return {"reachable": False, "tau": None, "coverage": 0.0, "answered_precision": 0.0, "best_precision": 0.0}

    unique_taus = sorted({float(row["probability"]) for row in scores})
    candidate_taus = unique_taus + [0.0]
    best = None
    best_precision_row = None
    best_precision = -1.0
    for tau in candidate_taus:
        answered = [row for row in scores if float(row["probability"]) >= tau]
        if not answered:
            continue
        precision = sum(bool(row["correct"] and row["in_scope"]) for row in answered) / len(answered)
        coverage = len(answered) / len([row for row in scores if row["in_scope"]]) if any(row["in_scope"] for row in scores) else 0.0
        if precision > best_precision:
            best_precision = precision
            best_precision_row = {
                "tau": float(tau),
                "coverage": coverage,
                "answered_precision": precision,
            }
        if precision >= target_precision:
            best = {
                "reachable": True,
                "tau": float(tau),
                "coverage": coverage,
                "answered_precision": precision,
            }
            break

    if best is not None:
        return best
    result = dict(best_precision_row or {"tau": None, "coverage": 0.0, "answered_precision": 0.0})
    result["reachable"] = False
    result["best_precision"] = best_precision if best_precision >= 0 else 0.0
    return result


def select_low_no_match_threshold(scores: list[dict], max_no_match_rate: float = 0.05) -> float:
    in_scope = [row for row in scores if row["in_scope"]]
    if not in_scope:
        return 0.0
    unique_taus = sorted({float(row["probability"]) for row in in_scope}, reverse=True)
    for tau in unique_taus:
        no_match = sum(row["probability"] < tau for row in in_scope) / len(in_scope)
        if no_match <= max_no_match_rate:
            continue
    # LOW threshold: smallest probability threshold whose no-match rate is <= 5%.
    eligible = []
    for tau in sorted({float(row["probability"]) for row in scores}, reverse=False):
        no_match = sum(row["probability"] < tau for row in in_scope) / len(in_scope)
        if no_match <= max_no_match_rate:
            eligible.append(tau)
    return eligible[0] if eligible else 1.0


def wilson_interval(successes: int, n: int, z: float = 1.96) -> dict:
    if n <= 0:
        return {"point": 0.0, "low": 0.0, "high": 0.0}
    point = successes / n
    denominator = 1 + z * z / n
    centre = (point + z * z / (2 * n)) / denominator
    spread = z * math.sqrt(point * (1 - point) / n + z * z / (4 * n * n)) / denominator
    return {"point": point, "low": max(0.0, centre - spread), "high": min(1.0, centre + spread)}


def decision_splits(results: list[dict]) -> dict:
    counts = {"answered": 0, "clarify": 0, "no_match": 0}
    for row in results:
        raw = row.get("decision")
        if raw is None:
            raw = "answer" if not row.get("abstained") else "no_match"
        key = "answered" if raw == "answer" else raw
        if key in counts:
            counts[key] += 1
    total = sum(counts.values())
    return {
        decision: wilson_interval(count, total)
        for decision, count in counts.items()
    }


def top_k_accuracy(ranked_ids: list[str], expected_id: str, k: int) -> float:
    return float(expected_id in ranked_ids[:k])


def reciprocal_rank(ranked_ids: list[str], expected_id: str) -> float:
    for rank, guide_id in enumerate(ranked_ids, start=1):
        if guide_id == expected_id:
            return 1.0 / rank
    return 0.0


def ambiguity_rate(results: list[dict], threshold: float = 0.15) -> float:
    if not results:
        return 0.0
    ambiguous = sum(1 for row in results if row.get("relative_margin", 1.0) < threshold)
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


def bootstrap_ci(results: list[dict], metric: str, resamples: int = 1000, seed: int = 20261207) -> dict:
    rng = random.Random(seed)
    scoped = (
        [row for row in results if row["expected_guide_id"]]
        if metric in ("top1", "top3", "recall5", "mrr", "false_escalation")
        else [row for row in results if not row["expected_guide_id"]]
    )
    field = "decision" if metric == "false_escalation" else metric
    if not scoped:
        return {"point": 0.0, "low": 0.0, "high": 0.0}

    if metric == "false_escalation":
        point = sum(row.get("decision", "no_match" if row.get("abstained") else "answer") == "no_match" for row in scoped) / len(scoped)
    else:
        point = sum(float(row[field]) for row in scoped) / len(scoped)
    estimates = []
    for _ in range(resamples):
        sample = [scoped[rng.randrange(len(scoped))] for _ in scoped]
        if metric == "false_escalation":
            estimates.append(sum(row.get("decision", "no_match" if row.get("abstained") else "answer") == "no_match" for row in sample) / len(sample))
        else:
            estimates.append(sum(float(row[field]) for row in sample) / len(sample))

    estimates.sort()
    low = estimates[int(0.025 * (len(estimates) - 1))]
    high = estimates[int(0.975 * (len(estimates) - 1))]
    return {"point": point, "low": low, "high": high}


def summarize(results: list[dict], latencies_ms: list[float]) -> dict:
    in_scope = [row for row in results if row["expected_guide_id"]]
    out_of_scope = [row for row in results if not row["expected_guide_id"]]

    top1 = sum(row["top1"] for row in in_scope) / len(in_scope) if in_scope else 0.0
    top3 = sum(row["top3"] for row in in_scope) / len(in_scope) if in_scope else 0.0
    recall5 = sum(row["recall5"] for row in in_scope) / len(in_scope) if in_scope else 0.0
    mrr = sum(row["mrr"] for row in in_scope) / len(in_scope) if in_scope else 0.0

    answered = [row for row in in_scope if row.get("decision", "no_match" if row.get("abstained") else "answer") == "answer"]
    answered_precision = (
        sum(row["top1"] for row in answered) / len(answered)
        if answered
        else 0.0
    )
    coverage = len(answered) / len(in_scope) if in_scope else 0.0
    clarify_rate = sum(row.get("decision") == "clarify" for row in in_scope) / len(in_scope) if in_scope else 0.0

    false_escalation = (
        sum(row.get("decision", "no_match" if row.get("abstained") else "answer") == "no_match" for row in in_scope) / len(in_scope)
        if in_scope
        else 0.0
    )
    abstain_scope = [row for row in results if row["expected_guide_id"] == "" or row["type"] == "short_ambiguous"]
    oos_rows = [row for row in results if row["expected_guide_id"] == ""]
    ambiguous_rows = [row for row in results if row["type"] == "short_ambiguous"]
    oos_abstain = sum(row.get("decision", "no_match" if row.get("abstained") else "answer") != "answer" for row in oos_rows) / len(oos_rows) if oos_rows else 0.0
    ambiguous_abstain = sum(row.get("decision", "no_match" if row.get("abstained") else "answer") != "answer" for row in ambiguous_rows) / len(ambiguous_rows) if ambiguous_rows else 0.0
    abstain_rate = sum(row.get("decision", "no_match" if row.get("abstained") else "answer") != "answer" for row in out_of_scope) / len(out_of_scope) if out_of_scope else 0.0

    per_type = {}
    types = sorted({row["type"] for row in results})
    for query_type in types:
        subset = [row for row in results if row["type"] == query_type]
        scoped = [row for row in subset if row["expected_guide_id"]]
        oos = [row for row in subset if not row["expected_guide_id"]]
        in_scope_subset = scoped
        unnecessary_clarify = sum(row.get("decision") == "clarify" for row in in_scope_subset) / len(in_scope_subset) if in_scope_subset else 0.0
        not_answered = sum(row.get("decision", "answer") != "answer" for row in subset) / len(subset) if subset else 0.0
        per_type[query_type] = {
            "count": len(subset),
            "top1": sum(row["top1"] for row in scoped) / len(scoped) if scoped else 0.0,
            "top3": sum(row["top3"] for row in scoped) / len(scoped) if scoped else 0.0,
            "recall5": sum(row["recall5"] for row in scoped) / len(scoped) if scoped else 0.0,
            "mrr": sum(row["mrr"] for row in scoped) / len(scoped) if scoped else 0.0,
            "false_escalation_rate": sum(row.get("decision") == "no_match" for row in scoped) / len(scoped) if scoped else 0.0,
            "abstain_rate": sum(row.get("decision", "no_match" if row.get("abstained") else "answer") != "answer" for row in oos) / len(oos) if oos else 0.0,
            "unnecessary_clarify_rate": unnecessary_clarify,
            "not_answered_rate": not_answered,
            "decision_splits": decision_splits(subset),
        }

    per_type_splits = {}
    for query_type in types:
        subset = [row for row in results if row["type"] == query_type]
        per_type_splits[query_type] = decision_splits(subset)

    return {
        "decision_splits": decision_splits(results),
        "per_type_decision_splits": per_type_splits,
        "top1": top1,
        "top1_ci": bootstrap_ci(results, "top1"),
        "top3_ci": bootstrap_ci(results, "top3"),
        "false_escalation_ci": bootstrap_ci(results, "false_escalation"),
        "top3": top3,
        "recall5": recall5,
        "mrr": mrr,
        "out_of_scope_abstain_rate": abstain_rate,
        "false_escalation_rate": false_escalation,
        "answered_precision": answered_precision,
        "coverage": coverage,
        "clarify_rate": clarify_rate,
        "oos_abstain": oos_abstain,
        "ambiguous_abstain": ambiguous_abstain,
        "ambiguity_rate": ambiguity_rate(results),
        "latency_p50_ms": percentile(latencies_ms, 0.50),
        "latency_p95_ms": percentile(latencies_ms, 0.95),
        "per_type": per_type,
        "in_scope_count": len(in_scope),
        "out_of_scope_count": len(out_of_scope),
    }
