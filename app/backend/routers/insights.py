from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DbSession
from sqlalchemy import func

from app.backend.database import get_db
from app.backend.services.rag_loader import get_engine
from app.backend import db_models, schemas

router = APIRouter(prefix="/api", tags=["insights"])


@router.get("/insights", response_model=schemas.InsightsOut)
def get_insights(db: DbSession = Depends(get_db)):
    # One grouped query instead of five separate COUNT queries.
    rows = (
        db.query(db_models.SupportSession.status, func.count(db_models.SupportSession.id))
        .group_by(db_models.SupportSession.status)
        .all()
    )
    by_status = {status: n for status, n in rows}
    guides_retrieved = (
        db.query(func.count(db_models.SupportSession.id))
        .filter(db_models.SupportSession.guide_id != "")
        .scalar() or 0
    )
    return schemas.InsightsOut(
        problems_analyzed=sum(by_status.values()),
        guides_retrieved=guides_retrieved,
        active_sessions=by_status.get("in_progress", 0),
        escalated=by_status.get("escalated", 0),
        solved=by_status.get("solved", 0),
    )


@router.get("/search", response_model=list[schemas.SearchResult])
def search(q: str = Query(..., min_length=1), db: DbSession = Depends(get_db)):
    engine = get_engine()
    lower_q = q.lower()
    results: list[schemas.SearchResult] = []

    for g in engine.guides:
        if lower_q in g.title.lower() or lower_q in g.guide_id.lower() or lower_q in g.problem.lower():
            results.append(schemas.SearchResult(
                type="guide", id=g.guide_id, title=g.title,
                subtitle=f"{g.category} · {g.collection.title()} guide",
            ))
        if len(results) >= 10:
            break

    sessions = (
        db.query(db_models.SupportSession)
        .filter(db_models.SupportSession.problem.ilike(f"%{q}%"))
        .limit(5)
        .all()
    )
    for s in sessions:
        results.append(schemas.SearchResult(
            type="session", id=s.id, title=s.problem, subtitle=f"Session · {s.status}",
        ))

    return results[:15]


@router.get("/health")
def health():
    engine = get_engine()
    return {"status": "ok", "guides_loaded": len(engine.guides)}
