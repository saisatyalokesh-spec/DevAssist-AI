from eval.metrics import (
    ambiguity_rate,
    reciprocal_rank,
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
