import csv

from eval.make_skeleton import build_rows, write_skeleton


def test_make_skeleton_is_deterministic_and_has_expected_counts(tmp_path):
    real_guides = tmp_path / "guides.json"
    real_guides.write_text(
        "[" + ",".join(
            '{"guide_id":"G-%02d","title":"Guide %02d"}' % (index, index)
            for index in range(1, 51)
        ) + "]",
        encoding="utf-8",
    )

    first_output = tmp_path / "first.csv"
    second_output = tmp_path / "second.csv"

    first = write_skeleton(first_output, real_guides)
    second = write_skeleton(second_output, real_guides)

    assert first == second
    assert len(first) == 205

    counts = {}
    for row in first:
        counts[row["type"]] = counts.get(row["type"], 0) + 1

    assert counts["short_ambiguous"] == 25
    assert counts["out_of_scope"] == 30
    assert sum(row["expected_guide_id"] != "" for row in first) == 150

    splits = {row["id"]: row["split"] for row in first}
    assert set(splits.values()) == {"dev", "test"}


def test_make_skeleton_preserves_filled_queries(tmp_path):
    guides = tmp_path / "guides.json"
    guides.write_text(
        '[{"guide_id":"G-001","title":"Guide"}]',
        encoding="utf-8",
    )
    output = tmp_path / "queries.csv"

    write_skeleton(output, guides)

    with output.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    rows[0]["query"] = "hand-written query"
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["id", "query", "expected_guide_id", "type", "split"],
        )
        writer.writeheader()
        writer.writerows(rows)

    rerun = write_skeleton(output, guides)
    preserved = next(row for row in rerun if row["id"] == rows[0]["id"])

    assert preserved["query"] == "hand-written query"
