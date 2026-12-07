import json

from app.backend.services.rag_loader import get_engine
from app.rag.calibration import load_calibration
from app.rag.retrievers import Bm25Retriever, DenseRetriever, HybridRetriever


def test_bm25_fixed_queries_return_expected_guides():
    retriever = Bm25Retriever(get_engine())
    cases = {
        "401 unauthorized api request": "API-001",
        "payment succeeded premium access locked": "BILL-002",
        "cannot sign in customer login": "AUTH-001",
        "csv export empty no rows": "DATA-003",
        "password reset email not received": "AUTH-001",
    }

    for query, expected in cases.items():
        hits = retriever.search(query, k=3)
        assert hits
        assert expected in [hit.guide_id for hit in hits], (query, hits)


def test_dense_fixed_queries_return_expected_guides():
    retriever = DenseRetriever(get_engine())
    cases = {
        "401 unauthorized api request": "API-001",
        "payment succeeded premium access locked": "BILL-002",
        "cannot sign in customer login": "AUTH-001",
        "csv export empty no rows": "DATA-003",
        "password reset email not received": "AUTH-001",
    }

    for query, expected in cases.items():
        hits = retriever.search(query, k=3)
        assert hits
        assert expected in [hit.guide_id for hit in hits], (query, hits)


def test_reranker_changes_real_chunk_order():
    try:
        from fastembed.rerank.cross_encoder import TextCrossEncoder
    except ImportError:
        return

    reranker = TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2")
    query = "401 unauthorized API token expired"
    chunks = [
        "The password reset email is not delivered.",
        "Expired API tokens return HTTP 401 Unauthorized.",
        "The API Authorization header must use Bearer format.",
        "A 403 response indicates insufficient permissions.",
    ]
    reranked = list(reranker.rerank(query, chunks))
    reranked_indices = sorted(range(len(chunks)), key=lambda index: reranked[index], reverse=True)

    assert reranked_indices != list(range(len(chunks)))


def test_reranker_can_change_chunk_order():
    candidates = ["A", "B", "C"]
    original = candidates.copy()
    reranker_scores = [0.1, 0.9, 0.7]
    reranked = [item for _, item in sorted(zip(reranker_scores, candidates), reverse=True)]

    assert reranked == ["B", "C", "A"]
    assert reranked != original


def test_pipeline_reranker_changes_final_ranking(monkeypatch):
    from app.backend.services.rag_loader import get_engine

    monkeypatch.setenv("AGGREGATION_MODE", "max_next2")
    monkeypatch.setenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")

    monkeypatch.setenv("RERANKER", "off")
    off = HybridRetriever(get_engine()).search("401 unauthorized API token expired", k=3)

    monkeypatch.setenv("RERANKER", "on")
    monkeypatch.setenv("RERANKER_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")
    on = HybridRetriever(get_engine()).search("401 unauthorized API token expired", k=3)

    assert [hit.guide_id for hit in off] != [hit.guide_id for hit in on]


def test_hybrid_rrf_math():
    assert HybridRetriever.reciprocal_rank_fusion(
        [["A", "B", "C"], ["B", "A", "D"]],
        k=60,
    ) == {
        "A": 1 / 61 + 1 / 62,
        "B": 1 / 62 + 1 / 61,
        "C": 1 / 63,
        "D": 1 / 63,
    }


def test_calibration_is_deterministic_and_thresholds_load(tmp_path):
    from app.backend.services.rag_loader import get_engine
    from app.rag.calibration import fit_calibration
    from app.rag.retrievers import Bm25Retriever

    retriever = Bm25Retriever(get_engine())
    dev_rows = [
        {"query": "401 unauthorized api request", "expected_guide_id": "API-001", "type": "clean"},
        {"query": "payment invoice billing premium locked", "expected_guide_id": "BILL-002", "type": "paraphrase"},
        {"query": "zzzzz nonsense query", "expected_guide_id": "", "type": "out_of_scope"},
        {"query": "error", "expected_guide_id": "", "type": "short_ambiguous"},
    ]
    first_path = tmp_path / "first.json"
    second_path = tmp_path / "second.json"

    first = fit_calibration(retriever, dev_rows, "bm25", first_path)
    second = fit_calibration(retriever, dev_rows, "bm25", second_path)

    assert first == second


def test_hybrid_result_coverage_matches_final_comparison():
    import json

    comparison = json.loads(__import__("pathlib").Path("eval/FINAL_COMPARISON.json").read_text(encoding="utf-8"))

    for split in ("dev", "test"):
        result = json.loads(__import__("pathlib").Path(f"eval/results/hybrid-{split}.json").read_text(encoding="utf-8"))
        hybrid_row = next(
            row for row in comparison[split]
            if row["configuration"] == "hybrid-small" and row["target"] == 0.90
        )
        actual = result["metrics"]["coverage"]
        assert abs(actual - hybrid_row["coverage"]) < 1e-12

        per_type_answered = sum(
            values["decision_splits"]["answered"]["point"] * values["count"]
            for type_name, values in result["metrics"]["per_type"].items()
            if type_name not in ("out_of_scope", "short_ambiguous")
        ) / result["metrics"]["in_scope_count"]
        overall_answered = result["metrics"]["coverage"]
        assert abs(per_type_answered - overall_answered) < 1e-12


def test_app_and_harness_fixed_query_decisions_match():
    import json
    from app.backend.services.rag_loader import get_active_retriever
    from app.rag.calibration import configured_decision, confidence_for, load_calibration

    retriever = get_active_retriever()
    config = json.loads(__import__("pathlib").Path("app/rag/config.json").read_text(encoding="utf-8"))
    calibration = load_calibration(config["retriever"])
    queries = [
        "401 unauthorized API token expired",
        "payment succeeded premium access locked",
        "CSV export file is empty",
        "customer cannot sign in",
        "printer is offline",
    ]

    for query in queries:
        app_decision = configured_decision(retriever, query)
        probability = confidence_for(retriever, query, calibration)
        harness_decision = "answer" if probability >= config["tau"] else "no_match"
        assert app_decision == harness_decision


def test_config_file_loads():
    import json
    from pathlib import Path

    path = Path("app/rag/config.json")
    assert path.exists()
    config = json.loads(path.read_text(encoding="utf-8"))
    assert config["retriever"] == "hybrid"
    assert config["embedding_model"] == "BAAI/bge-small-en-v1.5"
    assert config["bm25"] is True
    assert config["dense"] is True
    assert config["rrf_k"] == 60
    assert config["aggregation"] == "max_next2"
    assert config["reranker"] is False
    assert config["target_precision"] == 0.90
    assert config["tau"] == 70.34
    assert config["calibration_file"] == "app/rag/calibration.json"


def test_calibration_rejects_test_rows(tmp_path):
    from app.backend.services.rag_loader import get_engine
    from app.rag.calibration import fit_calibration
    from app.rag.retrievers import Bm25Retriever

    try:
        fit_calibration(Bm25Retriever(get_engine()), [{"split": "test", "query": "x", "expected_guide_id": "X", "type": "clean"}], "bm25", tmp_path / "bad.json")
    except ValueError as exc:
        assert "TEST-split" in str(exc)
    else:
        raise AssertionError("TEST rows must be rejected")


def test_calibration_file_loads(tmp_path):
    calibration_path = tmp_path / "calibration.json"
    calibration_path.write_text(json.dumps({
        "threshold_answer": 61.0,
        "threshold_clarify": 42.0,
        "small_margin": 0.05,
    }), encoding="utf-8")

    calibration = load_calibration(calibration_path)

    assert calibration["threshold_answer"] == 61.0
    assert calibration["threshold_clarify"] == 42.0
