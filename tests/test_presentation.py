"""Smoke test: the slide deck builds from the result CSVs and every main slide has notes."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "benchmarks" / "results"


def _load_builder():
    spec = importlib.util.spec_from_file_location(
        "build_pptx", ROOT / "presentation" / "build_pptx.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(not (RESULTS / "summary.csv").exists(),
                    reason="run the benchmark first")
def test_deck_builds_with_notes():
    builder = _load_builder()
    prs = builder.build(builder.load())
    slides = list(prs.slides)
    assert 16 <= len(slides) <= 24  # 16 main slides + backups
    for slide in slides[:16]:
        notes = slide.notes_slide.notes_text_frame.text
        assert notes.startswith("SAY:") and "IF ASKED:" in notes


def test_sci_format():
    builder = _load_builder()
    assert builder.sci(1.3e-07) == "1.3 × 10⁻⁷"
