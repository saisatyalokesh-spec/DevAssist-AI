from eval.metrics import (
    ambiguity_rate,
    reciprocal_rank,
    decision_splits,
    wilson_interval,
    select_precision_threshold,
    summarize,
    threshold_sweep,
    top_k_accuracy,
)


def test_top_k_and_reciprocal_rank():
    assert top_k_accuracy(["A", "B", "C"], "B", 1) == 0.0
    assert top_k_accuracy(["A", "B", "C"], "B", 3) == 1.0
    assert reciprocal_rank(["A", "B", "C"], "B") == 0.5
    assert reciprocal_rank(["A", "B", "C"], "Z") == 0.0


def test_summarize_tiny_case():
    rows = [
        {
            "expected_guide_id": "A", "top1": 1.0, "top3": 1.0,
            "recall5": 1.0, "mrr": 1.0, "abstained": False,
            "margin": 2.0, "top_score": 30.0, "type": "clean",
        },
        {
            "expected_guide_id": "B", "top1": 0.0, "top3": 1.0,
            "recall5": 1.0, "mrr": 0.5, "abstained": True,
            "margin": 4.0, "top_score": 10.0, "type": "paraphrase",
        },
        {
            "expected_guide_id": "", "top1": 0.0, "top3": 0.0,
            "recall5": 0.0, "mrr": 0.0, "abstained": True,
            "margin": 1.0, "top_score": 5.0, "type": "out_of_scope",
        },
    ]

    metrics = summarize(rows, [20.0, 40.0])

    assert metrics["top1"] == 0.5
    assert metrics["top3"] == 1.0
    assert metrics["recall5"] == 1.0
    assert metrics["mrr"] == 0.75
    assert metrics["out_of_scope_abstain_rate"] == 1.0
    assert metrics["false_escalation_rate"] == 0.5
    assert metrics["latency_p50_ms"] == 30.0
    assert metrics["latency_p95_ms"] == 39.0
    assert ambiguity_rate(rows, threshold=5.0) == 1.0


def test_precision_threshold_chooses_smallest_tau_not_largest():
    scores = [
        {"probability": 99.0, "correct": True, "in_scope": True},
        {"probability": 95.0, "correct": True, "in_scope": True},
        {"probability": 90.0, "correct": True, "in_scope": True},
        {"probability": 70.0, "correct": False, "in_scope": True},
    ]
    result = select_precision_threshold(scores, 0.85)
    assert result["reachable"] is True
    assert result["tau"] == 90.0


def test_precision_threshold_synthetic_cases():
    ties = [
        {"probability": 0.9, "correct": True, "in_scope": True},
        {"probability": 0.9, "correct": True, "in_scope": True},
        {"probability": 0.8, "correct": False, "in_scope": True},
    ]
    assert select_precision_threshold(ties, 0.90)["tau"] == 0.9
    assert select_precision_threshold(ties, 0.90)["coverage"] == 2 / 3

    unreachable = [
        {"probability": 0.9, "correct": False, "in_scope": True},
        {"probability": 0.8, "correct": True, "in_scope": True},
    ]
    unreachable_result = select_precision_threshold(unreachable, 0.95)
    assert unreachable_result["reachable"] is False
    assert unreachable_result["best_precision"] == 0.5

    all_correct = [
        {"probability": 0.9, "correct": True, "in_scope": True},
        {"probability": 0.8, "correct": True, "in_scope": True},
    ]
    assert select_precision_threshold(all_correct, 0.90)["reachable"] is True


def test_wilson_edge_cases_and_decision_splits():
    zero = wilson_interval(0, 10)
    one = wilson_interval(10, 10)
    assert zero["point"] == 0.0
    assert zero["high"] > 0.0
    assert one["point"] == 1.0
    assert one["low"] < 1.0

    splits = decision_splits([
        {"decision": "answer", "abstained": False},
        {"decision": "clarify", "abstained": False},
        {"decision": "no_match", "abstained": True},
    ])
    assert abs(splits["answered"]["point"] + splits["clarify"]["point"] + splits["no_match"]["point"] - 1.0) < 1e-12


def test_threshold_sweep_abstention_metrics():
    rows = [
        {"top_score": 5.0, "expected_guide_id": ""},
        {"top_score": 20.0, "expected_guide_id": "A"},
    ]

    sweep = threshold_sweep(rows)

    assert sweep[0]["threshold"] == 0
    assert sweep[0]["precision"] == 0.0
    assert sweep[0]["recall"] == 0.0
    assert sweep[10]["precision"] == 1.0
    assert sweep[10]["recall"] == 1.0
