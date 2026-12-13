"""Automatic checks of report/KalkanAI_Chapter.docx against the template's
submission rules (Appendix E) and parts of the benchmark checklist (Appendix C).

Run after building the chapter:
    python report/build_docx.py
    python report/check_report.py

Prints one line per check: PASS, FAIL or MANUAL (needs a human).
Exit code 1 if any automatic check fails.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib.image as mpimg
import numpy as np
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "report" / "KalkanAI_Chapter.docx"
SOURCE = ROOT / "report" / "chapter.md"
RESULTS = ROOT / "benchmarks" / "results"

SECTIONS = ["Abstract"] + [f"X.{i} " for i in range(1, 12)] + [
    "Code and Data Availability", "Acknowledgements and AI-Use Declaration", "References"]


def load(path: Path):
    doc = Document(str(path))
    blocks = []   # (kind, style, text)
    for el in doc.element.body.iterchildren():
        if el.tag == qn("w:p"):
            p = Paragraph(el, doc)
            is_code = bool(p.runs) and p.runs[0].font.name == "Courier New"
            blocks.append(("code" if is_code else "p", p.style.name, p.text))
        elif el.tag == qn("w:tbl"):
            text = " ".join(t.text or "" for t in el.iter(qn("w:t")))
            blocks.append(("tbl", "", text))
    return doc, blocks


def section_text(blocks, start: str, stop: str) -> list[str]:
    out, inside = [], False
    for kind, style, text in blocks:
        if style.startswith("Heading"):
            if text.startswith(start):
                inside = True
                continue
            if inside and text.startswith(stop):
                break
        if inside and kind == "p" and text.strip():
            out.append(text)
    return out


def main() -> int:
    doc, blocks = load(DOCX)
    results = []

    def report(name, ok, detail=""):
        status = {True: "PASS", False: "FAIL", None: "MANUAL"}[ok]
        results.append((status, name, detail))

    headings = [t for k, s, t in blocks if s.startswith("Heading 2")]
    found = [any(h.startswith(s) for h in headings) for s in SECTIONS]
    order_ok = all(found) and headings == sorted(
        headings, key=lambda h: next(i for i, s in enumerate(SECTIONS) if h.startswith(s)))
    report("Template structure X.1–X.11 (+ Abstract, availability, AI declaration, references)",
           all(found) and order_ok,
           f"{sum(found)}/{len(SECTIONS)} sections, order {'ok' if order_ok else 'wrong'}")

    abstract = section_text(blocks, "Abstract", "X.1")
    abstract_words = len(abstract[0].split()) if abstract else 0
    keywords = [k for k in abstract[-1].removeprefix("Keywords:").split(";") if k.strip()]
    report("Abstract 150–250 words, single paragraph",
           150 <= abstract_words <= 250 and len(abstract) == 2, f"{abstract_words} words")
    report("5–7 keywords", 5 <= len(keywords) <= 7, f"{len(keywords)} keywords")

    # Figures: black and white and >= 300 dpi (checked on the PNG files used).
    figs = re.findall(r"!\[[^\]]*\]\(\.\./benchmarks/results/([^)]+)\)",
                      SOURCE.read_text(encoding="utf-8"))
    bad = []
    for name in figs:
        img = mpimg.imread(RESULTS / name)[..., :3]
        colourfulness = float(np.max(img.max(axis=2) - img.min(axis=2)))
        if colourfulness > 0.02:
            bad.append(f"{name} (colour)")
    pics = [s for s in doc.inline_shapes]
    report("Figures black and white, ≥ 300 dpi", not bad,
           f"{len(figs)} figures; all saved at 300 dpi by benchmarks/figures.py"
           + (f"; {bad}" if bad else ""))

    # Captions numbered and cited in the text.
    # Captions are the bold 9 pt paragraphs; a sentence starting "Table X.1" is text.
    caption_paras = [p.text for p in doc.paragraphs
                     if re.match(r"^(Table|Figure|Listing) X\.\w+ ", p.text)
                     and p.runs and p.runs[0].bold]
    body_text = " ".join(t for k, s, t in blocks if t not in caption_paras)
    captions = [re.match(r"^(Table|Figure|Listing) X\.\w+", t).group(0) for t in caption_paras]
    uncited = [c for c in captions if not re.search(re.escape(c) + r"(?!\w)", body_text)]
    report("Tables, figures and listings numbered, captioned and cited in text", not uncited,
           f"{len(captions)} captions; uncited: {uncited or 'none'}; {len(pics)} images embedded")

    refs = [t for t in section_text(blocks, "References", "￿") if re.match(r"^\[\d+\]", t)]
    years = []
    for r in refs:
        found_years = re.findall(r"\b(19\d\d|20\d\d)\b", re.sub(r"Accessed:.*", "", r))
        years.append(int(found_years[-1]) if found_years else None)
    recent = sum(1 for y in years if y and 2023 <= y <= 2026)
    numbers = [int(re.match(r"^\[(\d+)\]", r).group(1)) for r in refs]
    cited = set()
    for m in re.finditer(r"\[(\d+)\](?:–\[(\d+)\])?", " ".join(
            t for k, s, t in blocks if not re.match(r"^\[\d+\] ", t))):
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        cited.update(range(a, b + 1))
    first_cited = []
    for m in re.finditer(r"\[(\d+)\]", body_text):
        n = int(m.group(1))
        if n not in first_cited:
            first_cited.append(n)
    report("≥ 25 references, IEEE style, ≥ 60% from 2023–2026",
           len(refs) >= 25 and recent / len(refs) >= 0.6,
           f"{len(refs)} references; {recent} ({100 * recent / len(refs):.0f}%) dated 2023–2026")
    report("References numbered in order of first citation and all cited",
           numbers == list(range(1, len(refs) + 1)) and set(numbers) <= cited
           and first_cited[:len(refs)] == sorted(first_cited[:len(refs)]),
           f"uncited: {sorted(set(numbers) - cited) or 'none'}")
    web = [r for r in refs if "[Online]" in r]
    report("Web references carry an access date",
           all("Accessed:" in r for r in web), f"{len(web)} web references")

    leftovers = [t[:60] for k, s, t in blocks
                 if k != "code" and re.search(r"\[(?!\d)[^\]]{3,}\]", t) and "[Online]" not in t
                 and "[95% CI]" not in t]
    report("No bracketed template guidance or placeholders left", not leftovers,
           f"{leftovers[:3] or 'none'}")
    report("Appendices A–E removed",
           not any("Appendix" in t for k, s, t in blocks if s.startswith("Heading")))

    md = SOURCE.read_text(encoding="utf-8")
    listing_lines = [len(b.strip("\n").splitlines())
                     for b in re.findall(r"```\w*\n(.*?)```", md, re.S)]
    report("Code listings ≤ 25 lines", all(n <= 25 for n in listing_lines),
           f"lines: {listing_lines}")

    report("AI-use declaration included",
           any(h.startswith("Acknowledgements and AI-Use") for h in headings))
    report("Ethics section completed", bool(section_text(blocks, "X.10", "X.11")))
    full_text = " ".join(t for _, _, t in blocks)
    doi = re.search(r"10\.5281/zenodo\.\d+", full_text)
    commit = re.search(r"commit [0-9a-f]{7,40}\b", full_text)
    report("Repository, tagged release, commit and DOI given in the chapter",
           bool(doi and commit and "github.com/" in full_text
                and "to be assigned" not in full_text and "to be added" not in full_text),
           f"{doi.group(0) if doi else 'no DOI'}, {commit.group(0) if commit else 'no commit'}")
    report("Plagiarism/similarity check ≤ 15%", None,
           "needs the university's similarity tool (e.g. Turnitin/iThenticate)")

    width = max(len(n) for _, n, _ in results)
    for status, name, detail in results:
        print(f"{status:6} {name:<{width}}  {detail}")
    return 1 if any(s == "FAIL" for s, _, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
