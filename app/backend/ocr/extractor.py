"""
Screenshot OCR extraction.

This is your "FAST IMAGE OCR" notebook cell, made server-safe:
  * the hardcoded Windows tesseract.exe path is replaced with an
    environment variable (TESSERACT_CMD) that only gets set if provided —
    on Linux/macOS, pytesseract finds `tesseract` on PATH automatically.
  * works on in-memory bytes (an uploaded file) as well as a path on disk,
    since the notebook version only supported a file path via the CLI.
  * if pytesseract / the tesseract binary isn't installed, this fails with
    a clear, catchable error instead of crashing the whole API — the route
    that calls this tells the user OCR isn't available rather than 500ing.
"""

from __future__ import annotations

import io
import os
import re
import time

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_OCR_WIDTH = 1280
# Reject absurdly large images before decoding (decompression-bomb guard).
Image.MAX_IMAGE_PIXELS = 40_000_000

# Only real HTTP status codes count as an extracted "status" (the old regex
# matched any 3-digit number, e.g. "100 ms" or a port).
HTTP_STATUS_CODES = {
    400, 401, 402, 403, 404, 405, 408, 409, 410, 415, 422, 429,
    500, 501, 502, 503, 504,
}

_tess_cmd = os.environ.get("TESSERACT_CMD")
_OCR_IMPORT_ERROR: Exception | None = None

try:
    import pytesseract

    if _tess_cmd:
        pytesseract.pytesseract.tesseract_cmd = _tess_cmd
    OCR_AVAILABLE = True
except ImportError as exc:  # pragma: no cover - environment dependent
    OCR_AVAILABLE = False
    _OCR_IMPORT_ERROR = exc


class OcrUnavailableError(RuntimeError):
    pass


class InvalidImageError(ValueError):
    pass


def _prepare_image(image: Image.Image) -> tuple[Image.Image, tuple[int, int]]:
    """Resize and simplify the screenshot before OCR (unchanged from notebook)."""
    image = image.convert("RGB")
    original_size = image.size

    if image.width > MAX_OCR_WIDTH:
        new_width = MAX_OCR_WIDTH
        new_height = int(image.height * new_width / image.width)
        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

    image = ImageOps.grayscale(image)
    image = ImageOps.autocontrast(image)
    return image, original_size


def extract_text_from_bytes(image_bytes: bytes) -> dict:
    """Run OCR on an uploaded image's raw bytes. Returns text + timing/size info."""
    if not OCR_AVAILABLE:
        raise OcrUnavailableError(
            "OCR is not available on this server. Install Tesseract OCR "
            "(https://github.com/tesseract-ocr/tesseract) and the pytesseract "
            "package, then restart the backend. "
            f"(import error: {_OCR_IMPORT_ERROR})"
        )

    start = time.perf_counter()
    try:
        raw_image = Image.open(io.BytesIO(image_bytes))
        raw_image = ImageOps.exif_transpose(raw_image)
        image, original_size = _prepare_image(raw_image)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
        raise InvalidImageError("The uploaded file is not a readable image.") from exc

    try:
        text = pytesseract.image_to_string(image, config="--oem 3 --psm 6").strip()
    except pytesseract.TesseractNotFoundError as exc:  # binary missing, package present
        raise OcrUnavailableError(
            "The Tesseract OCR binary was not found on this server. Install it "
            "or set TESSERACT_CMD to its full path."
        ) from exc
    elapsed = time.perf_counter() - start

    return {
        "text": text,
        "original_size": {"width": original_size[0], "height": original_size[1]},
        "ocr_size": {"width": image.width, "height": image.height},
        "elapsed_seconds": round(elapsed, 2),
    }


def extract_error_fields(ocr_text: str) -> dict:
    """
    Best-effort structured extraction from raw OCR text, for the
    'Extracted Context' UI shown in spec section 21 (endpoint / error code).
    This is a light heuristic pass, not a model — good enough to populate the
    UI fields; the full text is always still passed into the RAG pipeline.
    """
    endpoint_match = re.search(r"(?:GET|POST|PUT|PATCH|DELETE)\s+(/\S+)", ocr_text)
    status_line = None
    for m in re.finditer(r"\b([1-5]\d{2})\b[ \t]*([A-Za-z][A-Za-z ]{2,30})?", ocr_text):
        if int(m.group(1)) in HTTP_STATUS_CODES:
            status_line = m.group(0).strip()
            break
    error_code_match = re.search(r'"error"\s*:\s*"([^"]+)"', ocr_text)

    return {
        "endpoint": endpoint_match.group(1) if endpoint_match else None,
        "status_line": status_line,
        "error_code": error_code_match.group(1) if error_code_match else None,
    }
