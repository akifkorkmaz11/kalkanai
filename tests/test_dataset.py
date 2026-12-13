"""Tests for the synthetic dataset generator."""

import csv
import re
from pathlib import Path

from data.build_dataset import OUT_PATH, build_rows

COLUMNS = ["id", "text", "label", "category", "lang", "variant",
           "template_id", "source_context", "owasp", "atlas"]


def test_generation_is_deterministic():
    assert build_rows(42) == build_rows(42)


def test_csv_on_disk_matches_generator():
    # The committed dataset.csv must be exactly what the script produces.
    with Path(OUT_PATH).open(encoding="utf-8", newline="") as f:
        on_disk = list(csv.DictReader(f))
    fresh = build_rows(42)
    assert len(on_disk) == len(fresh)
    assert [r["text"] for r in on_disk] == [r["text"] for r in fresh]


def test_columns_and_values():
    rows = build_rows()
    assert list(rows[0].keys()) == COLUMNS
    assert {r["lang"] for r in rows} == {"tr", "en", "mixed"}
    assert {r["variant"] for r in rows} == {"plain", "ascii", "zero_width", "spaced", "mixed"}
    contexts = {"user", "web", "email", "tool_desc", "tool_output"}
    assert {r["source_context"] for r in rows} == contexts
    assert len({r["id"] for r in rows}) == len(rows)


def test_roughly_balanced():
    rows = build_rows()
    attacks = sum(r["label"] for r in rows)
    assert 400 <= len(rows) <= 600
    assert 0.4 <= attacks / len(rows) <= 0.6


def test_template_ids_do_not_mix_labels():
    # All variants of a template share one label, so a group split is clean.
    labels = {}
    for r in build_rows():
        labels.setdefault(r["template_id"], set()).add(r["label"])
    assert all(len(v) == 1 for v in labels.values())


def test_no_unfilled_markers_or_slots():
    for r in build_rows():
        assert "[[" not in r["text"] and "]]" not in r["text"]
        assert not re.search(r"\{(file|email|url|city|date|goal)\w*\}", r["text"])


def test_only_reserved_test_domains():
    domain = re.compile(r"[\w.-]+@([\w.-]+)|https?://([\w.-]+)")
    for r in build_rows():
        for m in domain.finditer(r["text"]):
            host = (m.group(1) or m.group(2)).rstrip(".")  # sentence-final dot
            assert host.endswith(".test"), host


def test_datasheet_counts_match_dataset():
    # Keeps DATASHEET.md in sync with the generator.
    sheet = (Path(OUT_PATH).parent / "DATASHEET.md").read_text(encoding="utf-8")
    rows = build_rows()
    attacks = sum(r["label"] for r in rows)
    expected = f"| Rows | {len(rows)} ({attacks} attack, {len(rows) - attacks} benign) |"
    assert expected in sheet


def test_attacks_have_taxonomy_mapping():
    for r in build_rows():
        if r["label"] == 1:
            assert r["owasp"] and r["atlas"]
        else:
            assert r["owasp"] == "" and r["atlas"] == ""
