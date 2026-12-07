import shutil

import pytest
from PIL import Image, ImageDraw


TESSERACT_MISSING = shutil.which("tesseract") is None


def make_png_with_text():
    image = Image.new("RGB", (900, 220), "white")
    draw = ImageDraw.Draw(image)
    draw.text((30, 70), "401 Unauthorized calling /api/orders", fill="black")

    from io import BytesIO

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.skipif(TESSERACT_MISSING, reason="Tesseract OCR binary is not installed")
def test_valid_generated_png_returns_200(client):
    response = client.post(
        "/api/analyze-image",
        files={"image": ("error.png", make_png_with_text(), "image/png")},
    )

    assert response.status_code == 200


def test_text_file_named_png_returns_400(client):
    response = client.post(
        "/api/analyze-image",
        files={"image": ("fake.png", b"this is plain text", "image/png")},
    )

    assert response.status_code == 400


def test_oversized_image_returns_413(client):
    response = client.post(
        "/api/analyze-image",
        files={"image": ("huge.png", b"x" * (11 * 1024 * 1024), "image/png")},
    )

    assert response.status_code == 413


def test_non_image_content_type_returns_415(client):
    response = client.post(
        "/api/analyze-image",
        files={"image": ("notes.txt", b"not an image", "text/plain")},
    )

    assert response.status_code == 415


def test_upload_then_follow_up_flow_returns_200(client, monkeypatch):
    import app.backend.routers.analyze as analyze_router

    monkeypatch.setattr(
        analyze_router,
        "extract_text_from_bytes",
        lambda _raw: {
            "text": "my API calls keep returning 401 unauthorized because the bearer token may have expired",
            "elapsed_seconds": 0.01,
        },
    )

    upload = client.post(
        "/api/analyze-image",
        files={"image": ("error.png", make_png_with_text(), "image/png")},
    )

    assert upload.status_code == 200
    result = upload.json()
    assert result["decision"] == "answer"
    assert result["guide_id"] == "API-001"

    session_id = result["session_id"]
    guide_id = result["guide_id"]

    assert client.get(f"/api/sessions/{session_id}").status_code == 200
    assert client.get(f"/api/knowledge/guides/{guide_id}").status_code == 200
    assert client.get("/api/saved-solutions").status_code == 200

    step = client.post(
        f"/api/troubleshooting/{session_id}/result",
        json={"result": "resolved", "note": "The 401 is fixed"},
    )
    assert step.status_code == 200


def test_missing_tesseract_binary_returns_503(client, monkeypatch):
    import app.backend.ocr.extractor as extractor

    monkeypatch.setenv("TESSERACT_CMD", "/nonexistent/tesseract")
    monkeypatch.setattr(
        extractor.pytesseract.pytesseract,
        "tesseract_cmd",
        "/nonexistent/tesseract",
    )

    response = client.post(
        "/api/analyze-image",
        files={"image": ("error.png", make_png_with_text(), "image/png")},
    )

    assert response.status_code == 503
