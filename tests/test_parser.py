from pathlib import Path

from app.rag.parser import load_knowledge_base


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "app" / "backend" / "data" / "raw"


def test_knowledge_base_parses_expected_guides():
    guides = load_knowledge_base(
        RAW_DIR / "Common_Problems_RAG_Knowledge_Base.docx",
        RAW_DIR / "Complex_Problems_RAG_Knowledge_Base.docx",
    )

    assert len(guides) == 50

    guide_ids = [guide.guide_id for guide in guides]
    assert len(guide_ids) == len(set(guide_ids))

    for guide in guides:
        assert guide.steps, f"{guide.guide_id} has no troubleshooting steps"
        assert guide.team.strip(), f"{guide.guide_id} has no responsible team"
        assert guide.solution.strip(), f"{guide.guide_id} has no solution"
