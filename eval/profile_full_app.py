from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
PORT = 8011


def post_json(url: str, payload: dict) -> None:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        response.read()


def main():
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.backend.main:app", "--host", "127.0.0.1", "--port", str(PORT)],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        ps_process = psutil.Process(process.pid)
        rss_before = ps_process.memory_info().rss / (1024 * 1024)

        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=1) as response:
                    response.read()
                break
            except Exception:
                time.sleep(0.25)

        for index in range(20):
            post_json(
                f"http://127.0.0.1:{PORT}/api/analyze-text",
                {"problem": f"401 unauthorized API token expired request {index}"},
            )

        rss_after = ps_process.memory_info().rss / (1024 * 1024)
        result = {
            "rss_before_mb": rss_before,
            "rss_after_20_requests_mb": rss_after,
            "under_450_mb": rss_after < 450,
            "requests": 20,
        }
        print(json.dumps(result, indent=2))
        (ROOT / "eval" / "FULL_APP_MEMORY.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    finally:
        process.terminate()
        process.wait(timeout=10)


if __name__ == "__main__":
    main()
