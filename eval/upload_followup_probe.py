from __future__ import annotations

import os
import sys
import tempfile
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_temp_db = tempfile.TemporaryDirectory(prefix="devassist-upload-probe-")
os.environ["DATABASE_URL"] = f"sqlite:///{_temp_db.name.replace(chr(92), '/')}/probe.db"

from fastapi.testclient import TestClient

import app.backend.routers.analyze as analyze_router
from app.backend.database import Base, engine
from app.backend.main import app


analyze_router.extract_text_from_bytes = lambda _raw: {
    "text": "my API calls keep returning 401 unauthorized because the bearer token may have expired",
    "elapsed_seconds": 0.01,
}


def main() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    image_buffer = BytesIO()
    image = Image.new("RGB", (900, 220), "white")
    draw = ImageDraw.Draw(image)
    draw.text((30, 70), "401 Unauthorized calling /api/orders")
    image.save(image_buffer, format="PNG")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(
            "/api/analyze-image",
            files={"image": ("error.png", image_buffer.getvalue(), "image/png")},
        )
        print("analyze-image", response.status_code, response.text)
        result = response.json()
        session_id = result.get("session_id", "")
        guide_id = result.get("guide_id", "")
        print("ids", session_id, guide_id)

        urls = (
            ("GET", f"/api/sessions/{session_id}"),
            ("GET", f"/api/knowledge/guides/{guide_id}"),
            ("GET", "/api/saved-solutions"),
            ("POST", f"/api/troubleshooting/{session_id}/result"),
        )
        for method, url in urls:
            if method == "POST":
                followup = client.post(
                    url,
                    json={"result": "resolved", "note": "401 is fixed"},
                )
            else:
                followup = client.get(url)
            print(method, url, followup.status_code)

    engine.dispose()
    _temp_db.cleanup()


if __name__ == "__main__":
    main()
