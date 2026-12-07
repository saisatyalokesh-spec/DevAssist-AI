from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHILD = ROOT / "eval" / "profile_memory_child.py"
OUTPUT = ROOT / "eval" / "MEMORY_PROFILES.json"


def main():
    profiles = []
    for model_name in ("BAAI/bge-small-en-v1.5", "BAAI/bge-large-en-v1.5"):
        completed = subprocess.run(
            [sys.executable, str(CHILD), model_name],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        profiles.append(json.loads(completed.stdout.strip().splitlines()[-1]))

    OUTPUT.write_text(json.dumps({"profiles": profiles}, indent=2), encoding="utf-8")
    print(json.dumps({"profiles": profiles}, indent=2))
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
