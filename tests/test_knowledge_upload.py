import shutil
from pathlib import Path

from docx import Document


def create_valid_docx(path: Path):
    document = Document()
    document.add_paragraph("TEST-001 | Test upload guide")
    document.add_table(rows=2, cols=2)
    category_table = document.tables[-1]
    category_table.cell(0, 0).text = "Category"
    category_table.cell(0, 1).text = "Test"

    document.add_table(rows=1, cols=1)
    document.tables[-1].cell(0, 0).text = "1. Problem Statement"
    document.add_paragraph("A test problem.")

    document.add_table(rows=1, cols=1)
    document.tables[-1].cell(0, 0).text = "5. Troubleshooting Steps"
    document.add_paragraph("1. Follow the test step.")

    document.add_table(rows=1, cols=1)
    document.tables[-1].cell(0, 0).text = "7. Resolution / Solution"
    document.add_paragraph("The test problem is resolved.")

    document.add_table(rows=1, cols=1)
    document.tables[-1].cell(0, 0).text = "9. Escalation Criteria"
    document.add_paragraph("Escalate if the test remains unresolved.")

    document.add_table(rows=1, cols=1)
    document.tables[-1].cell(0, 0).text = "10. Responsible Support Team"
    document.add_paragraph("Test Team")

    document.save(path)


def configure_temporary_upload_paths(monkeypatch, tmp_path: Path):
    import app.backend.routers.knowledge as knowledge_router
    import app.backend.services.rag_loader as rag_loader

    project_root = Path(__file__).resolve().parents[1]
    real_raw = project_root / "app" / "backend" / "data" / "raw"
    temp_raw = tmp_path / "raw"
    temp_processed = tmp_path / "processed"
    temp_raw.mkdir()
    temp_processed.mkdir()

    temp_common = temp_raw / "Common_Problems_RAG_Knowledge_Base.docx"
    temp_complex = temp_raw / "Complex_Problems_RAG_Knowledge_Base.docx"
    shutil.copy(real_raw / "Common_Problems_RAG_Knowledge_Base.docx", temp_common)
    shutil.copy(real_raw / "Complex_Problems_RAG_Knowledge_Base.docx", temp_complex)

    monkeypatch.setattr(knowledge_router, "RAW_DIR", temp_raw)
    monkeypatch.setattr(knowledge_router, "COMMON_DOC_PATH", temp_common)
    monkeypatch.setattr(knowledge_router, "COMPLEX_DOC_PATH", temp_complex)
    monkeypatch.setattr(rag_loader, "RAW_DIR", temp_raw, raising=False)
    monkeypatch.setattr(rag_loader, "COMMON_DOC_PATH", temp_common)
    monkeypatch.setattr(rag_loader, "COMPLEX_DOC_PATH", temp_complex)
    monkeypatch.setattr(rag_loader, "GUIDES_CACHE_PATH", temp_processed / "guides.json")
    rag_loader.get_engine.cache_clear()

    return temp_raw


def test_junk_upload_returns_422(client, monkeypatch, tmp_path):
    configure_temporary_upload_paths(monkeypatch, tmp_path)

    response = client.post(
        "/api/knowledge/upload",
        data={"collection": "common"},
        files={"file": ("junk.docx", b"not a zip", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )

    assert response.status_code == 422


def test_oversized_upload_returns_413(client, monkeypatch, tmp_path):
    configure_temporary_upload_paths(monkeypatch, tmp_path)

    response = client.post(
        "/api/knowledge/upload",
        data={"collection": "common"},
        files={"file": ("large.docx", b"x" * (5 * 1024 * 1024 + 1), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )

    assert response.status_code == 413


def test_valid_docx_replaces_common_collection(client, monkeypatch, tmp_path):
    temp_raw = configure_temporary_upload_paths(monkeypatch, tmp_path)
    replacement = temp_raw / "replacement.docx"
    create_valid_docx(replacement)

    response = client.post(
        "/api/knowledge/upload",
        data={"collection": "common"},
        files={"file": ("replacement.docx", replacement.read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["collection"] == "common"
    assert data["guides_parsed"] == 1
