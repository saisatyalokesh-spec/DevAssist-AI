from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import StratifiedKFold


CALIBRATION_PATH = Path(__file__).resolve().parent / "calibration.json"
SMALL_MARGIN = 0.15
SEED = 20261207


def extract_features(retriever, query: str) -> list[float]:
    hits = retriever.search(query, k=5)
    top_score = hits[0].score if hits else 0.0
    second_score = hits[1].score if len(hits) > 1 else 0.0
    from app.rag.retrievers import HybridRetriever, DenseRetriever, Bm25Retriever

    dense_scores = []
    bm25_scores = []
    if isinstance(retriever, HybridRetriever):
        dense_scores = retriever.dense.search_chunk_scores(query)
        bm25_scores = retriever.bm25.search_chunk_scores(query)
    elif isinstance(retriever, DenseRetriever):
        dense_scores = retriever.search_chunk_scores(query)
    elif isinstance(retriever, Bm25Retriever):
        bm25_scores = retriever.search_chunk_scores(query)

    dense_top1_cos = max(0.0, dense_scores[0][1]) / 100.0 if dense_scores else 0.0
    dense_top1_cos = min(dense_top1_cos, 1.0)
    dense_second_cos = max(0.0, dense_scores[1][1]) / 100.0 if len(dense_scores) > 1 else 0.0
    dense_gap = max(0.0, dense_top1_cos - dense_second_cos)

    bm25_top1 = max(0.0, bm25_scores[0][1]) / 100.0 if bm25_scores else 0.0
    bm25_top1 = min(bm25_top1, 1.0)
    bm25_second = max(0.0, bm25_scores[1][1]) / 100.0 if len(bm25_scores) > 1 else 0.0
    bm25_gap = max(0.0, bm25_top1 - bm25_second)

    dense_top_guides = [chunk.guide_id for chunk, _ in dense_scores[:10]]
    bm25_top_guides = [chunk.guide_id for chunk, _ in bm25_scores[:10]]
    rank_agreement = 1.0 if dense_top_guides and bm25_top_guides and dense_top_guides[0] == bm25_top_guides[0] else 0.0
    top10_chunks = dense_scores[:10] if dense_scores else bm25_scores[:10]
    distinct_guides = len({chunk.guide_id for chunk, _ in top10_chunks})

    return [dense_top1_cos, dense_gap, bm25_top1, bm25_gap, rank_agreement, float(distinct_guides), float(len(query.split()))]


def cross_fitted_oof_scores(retriever, dev_rows: list[dict]) -> list[dict]:
    features = []
    labels = []
    for row in dev_rows:
        query = row["query"].strip()
        if not query:
            continue
        expected = row["expected_guide_id"]
        query_type = row["type"]
        if expected == "" or query_type in ("out_of_scope", "short_ambiguous"):
            label = 0
        else:
            hits = retriever.search(query, k=1)
            label = 1 if hits and hits[0].guide_id == expected else 0
        features.append(extract_features(retriever, query))
        labels.append(label)

    X = np.asarray(features, dtype=float)
    y = np.asarray(labels, dtype=int)
    if len(np.unique(y)) < 2:
        raise ValueError("Calibration requires both correct and incorrect DEV examples.")
    smallest_class = min(int(np.sum(y == label)) for label in np.unique(y))
    fold_count = min(5, len(y), smallest_class)
    if fold_count < 2:
        raise ValueError("Calibration requires at least two samples per class.")

    probabilities = np.zeros(len(y), dtype=float)
    folds = StratifiedKFold(n_splits=fold_count, shuffle=True, random_state=SEED)
    for train_indexes, test_indexes in folds.split(X, y):
        model = LogisticRegression(max_iter=1000, random_state=SEED, class_weight="balanced")
        model.fit(X[train_indexes], y[train_indexes])
        probabilities[test_indexes] = model.predict_proba(X[test_indexes])[:, 1]

    filtered_rows = [row for row in dev_rows if row["query"].strip()]
    return [{
        "probability": float(probabilities[index] * 100.0),
        "correct": bool(filtered_rows[index]["expected_guide_id"] and labels[index] == 1),
        "in_scope": bool(filtered_rows[index]["expected_guide_id"]),
        "type": filtered_rows[index]["type"],
    } for index in range(len(filtered_rows))]


def fit_calibration(retriever, dev_rows: list[dict], retriever_name: str | Path = "tfidf", path: Path = CALIBRATION_PATH) -> dict:
    if isinstance(retriever_name, Path):
        path = retriever_name
        retriever_name = "tfidf"
    if any(row.get("split") == "test" for row in dev_rows):
        raise ValueError("Calibration cannot use TEST-split rows.")

    features = []
    labels = []
    for row in dev_rows:
        query = row["query"].strip()
        if not query:
            continue
        expected = row["expected_guide_id"]
        query_type = row["type"]
        if expected == "" or query_type in ("out_of_scope", "short_ambiguous"):
            label = 0
        else:
            hits = retriever.search(query, k=1)
            label = 1 if hits and hits[0].guide_id == expected else 0
        features.append(extract_features(retriever, query))
        labels.append(label)

    X = np.asarray(features, dtype=float)
    y = np.asarray(labels, dtype=int)

    if len(np.unique(y)) < 2:
        raise ValueError("Calibration requires both correct and incorrect DEV examples.")

    # Cross-fitted probabilities: no row uses its own label during fitting.
    oof_probabilities = np.zeros(len(y), dtype=float)
    smallest_class = min(int(np.sum(y == label)) for label in np.unique(y))
    fold_count = min(5, len(y), smallest_class)
    if fold_count < 2:
        raise ValueError("Calibration requires at least two samples per class.")
    folds = StratifiedKFold(n_splits=fold_count, shuffle=True, random_state=SEED)
    for train_indexes, test_indexes in folds.split(X, y):
        fold_model = LogisticRegression(max_iter=1000, random_state=SEED, class_weight="balanced")
        fold_model.fit(X[train_indexes], y[train_indexes])
        oof_probabilities[test_indexes] = fold_model.predict_proba(X[test_indexes])[:, 1]

    # DEV-only threshold rule:
    # maximise out-of-scope + ambiguous abstain rate subject to in-scope false escalation <= 10%.
    from eval.metrics import select_precision_threshold, select_low_no_match_threshold

    tau_answer = 60.0
    tau_clarify = 45.0
    relative_margins = []
    for row in dev_rows[:len(y)]:
        hits = retriever.search(row["query"].strip(), k=5)
        top = hits[0].score if hits else 0.0
        second = hits[1].score if len(hits) > 1 else 0.0
        relative_margins.append((top - second) / top if top > 0 else 0.0)

    in_scope_indexes = [i for i, row in enumerate(dev_rows[:len(y)]) if row["expected_guide_id"] and row["type"] not in ("out_of_scope", "short_ambiguous")]
    abstain_indexes = [i for i, row in enumerate(dev_rows[:len(y)]) if row["type"] in ("out_of_scope", "short_ambiguous")]

    operating_scores = []
    for row_index, row in enumerate(dev_rows[:len(y)]):
        operating_scores.append({
            "probability": float(oof_probabilities[row_index] * 100.0),
            "correct": bool(row["expected_guide_id"] and labels[row_index] == 1),
            "in_scope": bool(row["expected_guide_id"]),
            "type": row["type"],
        })

    operating_90 = select_precision_threshold(operating_scores, 0.90)
    operating_85 = select_precision_threshold(operating_scores, 0.85)
    tau_answer = operating_90["tau"] if operating_90["reachable"] else 100.0
    tau_clarify = 0.0
    tau_low = select_low_no_match_threshold(operating_scores, 0.05)

    final_model = LogisticRegression(max_iter=1000, random_state=SEED, class_weight="balanced")
    final_model.fit(X, y)

    single_feature_index = int(np.argmax(np.abs(final_model.coef_[0])))
    isotonic = IsotonicRegression(out_of_bounds="clip")
    isotonic.fit(X[:, single_feature_index], y)
    isotonic_oof = np.zeros(len(y), dtype=float)
    for train_indexes, test_indexes in folds.split(X, y):
        fold_isotonic = IsotonicRegression(out_of_bounds="clip")
        fold_isotonic.fit(X[train_indexes, single_feature_index], y[train_indexes])
        isotonic_oof[test_indexes] = fold_isotonic.predict(X[test_indexes, single_feature_index])

    data = {
        "type": "logistic_regression",
        "coefficients": [float(value) for value in final_model.coef_[0]],
        "intercept": float(final_model.intercept_[0]),
        "threshold_answer": float(tau_answer),
        "threshold_clarify": float(tau_clarify),
        "tau_90": operating_90,
        "tau_85": operating_85,
        "tau_low": float(tau_low),
        "small_margin": SMALL_MARGIN,
        "seed": SEED,
        "cv_folds": 5,
        "dev_samples": len(features),
        "oof_abstain_rate": operating_90.get("coverage", 0.0),
        "isotonic_sanity": {
            "single_feature_index": single_feature_index,
            "oof_auc_proxy": float(np.mean(isotonic_oof)),
        },
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    existing[retriever_name] = data
    path.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    return data


def configured_decision(retriever, query: str) -> str:
    config_path = Path(__file__).resolve().parent / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    calibration_path = Path(config["calibration_file"])
    if not calibration_path.is_absolute():
        calibration_path = Path(__file__).resolve().parents[2] / calibration_path
    retriever_name = config.get("retriever", "hybrid")
    calibration = load_calibration(retriever_name, calibration_path)
    probability = confidence_for(retriever, query, calibration)
    hits = retriever.search(query, k=5)
    tau = float(config["tau"])
    if probability >= tau:
        return "answer"
    return "no_match"


def load_calibration(retriever_name: str | Path = "tfidf", path: Path = CALIBRATION_PATH) -> dict:
    if isinstance(retriever_name, Path):
        path = retriever_name
        retriever_name = "tfidf"
    if not path.exists():
        return {"threshold_answer": 60.0, "threshold_clarify": 45.0, "small_margin": SMALL_MARGIN}
    document = json.loads(path.read_text(encoding="utf-8"))
    return document.get(retriever_name, document)


def confidence_for(retriever, query: str, calibration: dict) -> float:
    values = extract_features(retriever, query)
    coefficients = calibration.get("coefficients")
    if coefficients:
        score = float(calibration.get("intercept", 0.0) + np.dot(coefficients, values))
        return float(100.0 / (1.0 + np.exp(-score)))
    return float(retriever.search(query, k=1)[0].score if retriever.search(query, k=1) else 0.0)
