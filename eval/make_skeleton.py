from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GUIDES_PATH = ROOT / "app" / "backend" / "data" / "processed" / "guides.json"
DEFAULT_OUTPUT = ROOT / "eval" / "queries.csv"
SEED = 20261207


def build_rows(guides_path: Path) -> list[dict]:
    with guides_path.open("r", encoding="utf-8") as handle:
        guides = json.load(handle)

    rows = []
    for guide_index, guide in enumerate(guides, start=1):
        guide_id = guide["guide_id"]
        guide_types = (
            "clean",
            "paraphrase",
            "noisy_typo" if guide_index % 2 else "multi_symptom",
        )
        for variant_index, query_type in enumerate(guide_types, start=1):
            rows.append(
                {
                    "id": f"G{guide_index:03d}-{variant_index}",
                    "query": "",
                    "expected_guide_id": guide_id,
                    "type": query_type,
                    "split": "",
                }
            )

    for index in range(1, 26):
        rows.append(
            {
                "id": f"SA-{index:03d}",
                "query": "",
                "expected_guide_id": "",
                "type": "short_ambiguous",
                "split": "",
            }
        )

    for index in range(1, 31):
        rows.append(
            {
                "id": f"OOS-{index:03d}",
                "query": "",
                "expected_guide_id": "",
                "type": "out_of_scope",
                "split": "",
            }
        )

    return assign_splits(rows)


def assign_splits(rows: list[dict]) -> list[dict]:
    by_type = defaultdict(list)
    for row in rows:
        by_type[row["type"]].append(row)

    rng = random.Random(SEED)
    for query_type in sorted(by_type):
        shuffled = list(by_type[query_type])
        rng.shuffle(shuffled)
        dev_count = int(len(shuffled) * 0.70)
        for index, row in enumerate(shuffled):
            row["split"] = "dev" if index < dev_count else "test"

    split_rank = {"dev": 0, "test": 1}
    type_rank = {
        "clean": 0,
        "paraphrase": 1,
        "noisy_typo": 2,
        "short_ambiguous": 3,
        "multi_symptom": 4,
        "out_of_scope": 5,
    }
    return sorted(
        rows,
        key=lambda row: (
            type_rank[row["type"]],
            split_rank[row["split"]],
            row["id"],
        ),
    )


def write_skeleton(output: Path, guides_path: Path = GUIDES_PATH) -> list[dict]:
    rows = build_rows(guides_path)

    if output.exists():
        existing = {}
        with output.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                existing[row["id"]] = row

        for row in rows:
            previous = existing.get(row["id"])
            if previous:
                row["query"] = previous.get("query", "")
                row["split"] = previous.get("split", row["split"])

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["id", "query", "expected_guide_id", "type", "split"],
        )
        writer.writeheader()
        writer.writerows(rows)

    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--guides", default=str(GUIDES_PATH))
    args = parser.parse_args()

    rows = write_skeleton(Path(args.out), Path(args.guides))
    print(f"Wrote {len(rows)} skeleton rows -> {args.out}")


if __name__ == "__main__":
    main()
