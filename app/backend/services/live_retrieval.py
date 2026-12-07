from __future__ import annotations

import json
import logging
from pathlib import Path

from app.backend.services.rag_loader import get_active_retriever, get_engine
from app.rag.calibration import load_calibration, confidence_for


logger = logging.getLogger(__name__)
CONFIG_PATH = Path(__file__).resolve().parents[2] / "rag" / "config.json"


def rank_query(query: str, k: int = 3) -> dict:
    try:
        retriever = get_active_retriever()
        retriever_name = "hybrid"
        hits = retriever.search(query, k=k)
    except Exception as exc:
        logger.warning("Hybrid retriever failed; falling back to TF-IDF: %s", exc)
        from app.rag.retrievers import TfidfRetriever

        retriever = TfidfRetriever(get_engine())
        retriever_name = "tfidf-fallback"
        hits = retriever.search(query, k=k)

    engine = get_engine()
    top3 = []
    ranked_guides = []
    for hit in hits:
        guide = engine.guide_by_id(hit.guide_id)
        if guide:
            top3.append({"guide_id": guide.guide_id, "title": guide.title, "score": float(hit.score)})
            ranked_guides.append((guide, float(hit.score)))

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8")) if CONFIG_PATH.exists() else {}
    tau = float(config.get("tau", 70.34))

    if retriever_name == "tfidf-fallback":
        confidence = float(hits[0].score if hits else 0.0)
    else:
        calibration_path = Path(config["calibration_file"])
        if not calibration_path.is_absolute():
            calibration_path = engine_path = Path(__file__).resolve().parents[3] / calibration_path
        calibration = load_calibration(config.get("retriever", "hybrid"), calibration_path)
        confidence = confidence_for(retriever, query, calibration)

    decision = "answer" if confidence >= tau else "no_match"
    return {
        "retriever": retriever_name,
        "decision": decision,
        "confidence": round(confidence, 4),
        "top3": top3,
        "ranked_guides": ranked_guides,
    }
