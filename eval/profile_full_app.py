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


def process_tree_rss(parent: psutil.Process) -> tuple[float, list[dict]]:
    processes = [parent]
    processes.extend(parent.children(recursive=True))
    rows = []
    total_mb = 0.0
    for child in processes:
        try:
            rss_mb = child.memory_info().rss / (1024 * 1024)
            total_mb += rss_mb
            rows.append({"pid": child.pid, "name": child.name(), "rss_mb": rss_mb})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return total_mb, rows


def main():
    venv_python = ROOT / ".venv311" / "Scripts" / "python.exe"
    base_python = str(venv_python) if venv_python.exists() else sys.executable
    process = subprocess.Popen(
        [base_python, "-m", "uvicorn", "app.backend.main:app", "--host", "127.0.0.1", "--port", str(PORT)],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        ps_process = psutil.Process(process.pid)
        rss_before, tree_before = process_tree_rss(ps_process)
        print("pid_tree_before")
        for row in tree_before:
            print(row)

        deadline = time.time() + 30
        health_ready = False
        while time.time() < deadline:
            if process.poll() is not None:
                stderr = process.stderr.read() if process.stderr else ""
                raise RuntimeError(f"Uvicorn exited before startup with code {process.returncode}: {stderr}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=1) as response:
                    response.read()
                health_ready = True
                break
            except Exception:
                time.sleep(0.25)
        if not health_ready:
            stderr = process.stderr.read() if process.stderr else ""
            raise RuntimeError(f"Uvicorn did not become healthy within 30 seconds: {stderr}")

        post_json(
            f"http://127.0.0.1:{PORT}/api/analyze-text",
            {"problem": "401 unauthorized API token expired"},
        )
        rss_after_first, tree_after_first = process_tree_rss(ps_process)
        print("pid_tree_after_first")
        for row in tree_after_first:
            print(row)

        if rss_after_first < 236.0:
            raise RuntimeError(
                f"Full-app RSS after first request was {rss_after_first:.1f} MB, "
                "below the model-only RSS sanity floor of 236 MB."
            )

        for index in range(1, 21):
            post_json(
                f"http://127.0.0.1:{PORT}/api/analyze-text",
                {"problem": f"401 unauthorized API token expired request {index}"},
            )

        rss_after, tree_after_20 = process_tree_rss(ps_process)
        print("pid_tree_after_20")
        for row in tree_after_20:
            print(row)
        result = {
            "rss_before_mb": rss_before,
            "rss_after_first_request_mb": rss_after_first,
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
