"""Build report/KalkanAI_Chapter.docx from report/chapter.md using the
book-chapter template (templates/Book_Chapter_Template.docx).

The template is not part of the repository (templates/ is git-ignored);
place your own copy there before building.

How it works (deliberately simple, no Markdown library):
  1. Open a copy of the template, so its page size, margins and styles
     (Heading 1/2/3, Normal, List Paragraph, bullet list) are kept.
  2. Take "prototype" paragraphs and the first table from the template
     (caption, listing, reference, table header/body cell formats).
  3. Delete the template body (guidance text and Appendices A-E).
  4. Read chapter.md line by line and append headings, paragraphs, lists,
     tables, figures and code listings, copying the prototype formatting.

Usage:
    python report/build_docx.py          # build the .docx
    python report/build_docx.py --pdf    # also export a PDF (Word or LibreOffice)

Author details live ONLY in the AUTHOR CONFIG block below.
"""

from __future__ import annotations

import argparse
import copy
import re
import shutil
import subprocess  # nosec B404 - only used to call Word/LibreOffice for PDF export
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

# ============================== AUTHOR CONFIG ==============================
# Edit this block only. The "*" marks the corresponding author in the byline;
# superscript numbers refer to AFFILIATIONS.
AUTHORS = [
    {"name": "Akif Korkmaz", "affiliations": [1], "corresponding": False},
    # Remove this entry if the instructor should not be listed as co-author.
    {"name": "Şeref Sağıroğlu", "affiliations": [1], "corresponding": True},
]
AFFILIATIONS = {
    1: "Department of Computer Engineering, Gazi University, Ankara, Türkiye",
}
# Shown on the "Corresponding author" line (temporarily the student's e-mail).
CORRESPONDING_EMAIL = "akif.korkmaz11@hotmail.com"
ORCIDS: dict[str, str] = {}   # e.g. {"Akif Korkmaz": "0000-0000-0000-0000"}; empty = omitted
CHAPTER_NUMBER = "X"          # replaces "X" in section numbers (X.1, Table X.1, ...)
# ===========================================================================

# ============================== RELEASE CONFIG =============================
# Filled in Stage 8, after the GitHub release and the Zenodo archive exist.
RELEASE = {
    "REPO_URL": "https://github.com/akifkorkmaz11/kalkanai",
    "ZENODO_DOI": "to be assigned at the v1.0 release",
    "COMMIT": "to be added at the v1.0 release",
}
# ===========================================================================

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "Book_Chapter_Template.docx"
SOURCE = ROOT / "report" / "chapter.md"
OUTPUT = ROOT / "report" / "KalkanAI_Chapter.docx"

TEXT_WIDTH_TWIPS = 7710          # template table width = text width (13.6 cm)
MAX_FIGURE_WIDTH = Cm(13.6)
KEEP_TABLE_CHARS = 700           # tables with less text than this never break
SUPERSCRIPT = str.maketrans("0123456789,", "⁰¹²³⁴⁵⁶⁷⁸⁹˒")
ESC_STAR, ESC_PIPE = "", ""   # placeholders for \* and \| escapes


def byline() -> str:
    """Return the author line, e.g. 'Akif Korkmaz¹, Şeref Sağıroğlu¹*'."""
    parts = []
    for a in AUTHORS:
        marks = ",".join(str(i) for i in a["affiliations"]).translate(SUPERSCRIPT)
        parts.append(a["name"] + marks + ("*" if a["corresponding"] else ""))
    return ", ".join(parts)


# --------------------------------------------------------------------------
# Template prototypes
# --------------------------------------------------------------------------
class Prototypes:
    """Formatting copied from template paragraphs, found by their text."""

    def __init__(self, doc):
        paras = doc.paragraphs

        def find(prefix: str) -> Paragraph:
            for p in paras:
                if p.text.strip().startswith(prefix):
                    return p
            raise SystemExit(f"Template paragraph starting with {prefix!r} not found. "
                             "Is templates/Book_Chapter_Template.docx the course template?")

        self.body = find("Keywords:")._p.pPr            # justified, 1.15, 6 pt after
        self.front = find("Repository:")._p.pPr         # author block lines
        self.bullet = find("C1:")._p.pPr                # List Paragraph + bullet numbering
        self.table_caption = find("Table X.1")._p.pPr   # centred, keep with next
        self.figure_caption = find("Figure X.1")._p.pPr
        self.listing_caption = find("Listing X.1")._p.pPr
        self.reference = find("[1] A. Author")._p.pPr
        self.listing = find("def encrypt")._p.pPr       # framed, indented code line
        self.table = copy.deepcopy(doc.tables[0]._tbl)  # header/body cell formats


def set_ppr(paragraph: Paragraph, ppr) -> None:
    """Replace a paragraph's properties with a copy of a prototype."""
    p = paragraph._p
    if p.pPr is not None:
        p.remove(p.pPr)
    p.insert(0, copy.deepcopy(ppr))


def add_run(paragraph, text, bold=False, italic=False, size=None, mono=False):
    run = paragraph.add_run(text)
    run.bold = bold or None
    run.italic = italic or None
    if mono:
        run.font.name = "Courier New"
        rpr = run._r.get_or_add_rPr()
        rpr.rFonts.set(qn("w:eastAsia"), "Courier New")
        rpr.rFonts.set(qn("w:cs"), "Courier New")
    if size:
        run.font.size = Pt(size / 2)   # size is given in half-points
    return run


INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\*[^*\s][^*]*?\*)")


def add_inline(paragraph, text: str, size=None, bold=False) -> None:
    """Add text with **bold**, *italic* and `code` spans as separate runs.

    size is in half-points (22 = 11 pt). Code is set 1 pt smaller.
    """
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            add_run(paragraph, unescape(part[2:-2]), bold=True, size=size)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            code_size = (size or 22) - 2
            add_run(paragraph, unescape(part[1:-1]), bold=bold, size=code_size, mono=True)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            add_run(paragraph, unescape(part[1:-1]), italic=True, bold=bold, size=size)
        else:
            add_run(paragraph, unescape(part), bold=bold, size=size)


def unescape(text: str) -> str:
    return text.replace(ESC_STAR, "*").replace(ESC_PIPE, "|")


# --------------------------------------------------------------------------
# Builder
# --------------------------------------------------------------------------
class ChapterBuilder:
    def __init__(self, template: Path):
        self.doc = Document(str(template))
        self.proto = Prototypes(self.doc)
        self.body = self.doc.element.body
        self.sect_pr = self.body.find(qn("w:sectPr"))
        # Remove all template content (guidance text, placeholders, Appendices A-E).
        for child in list(self.body):
            if child is not self.sect_pr:
                self.body.remove(child)

    # -- basic blocks ------------------------------------------------------
    def paragraph(self, ppr=None, style=None) -> Paragraph:
        p = self.doc.add_paragraph(style=style)
        if ppr is not None:
            set_ppr(p, ppr)
        return p

    def heading(self, text: str, level: int) -> None:
        p = self.paragraph(style=f"Heading {level}")
        add_inline(p, text)

    def body_text(self, text: str) -> None:
        p = self.paragraph(self.proto.body)
        if text.startswith("Keywords:"):
            add_run(p, "Keywords: ", bold=True)
            text = text[len("Keywords:"):].strip()
        add_inline(p, text)

    def bullet(self, text: str) -> None:
        p = self.paragraph(self.proto.bullet, style="List Paragraph")
        add_inline(p, text)

    def caption(self, text: str) -> None:
        if text.startswith("Table"):
            ppr = self.proto.table_caption
        elif text.startswith("Listing"):
            ppr = self.proto.listing_caption
        else:
            ppr = self.proto.figure_caption
        p = self.paragraph(ppr)
        add_inline(p, text, size=18, bold=True)

    def reference(self, text: str) -> None:
        p = self.paragraph(self.proto.reference)
        add_inline(p, text, size=18)

    def spacer(self) -> None:
        self.paragraph(self.proto.body)

    # -- front matter --------------------------------------------------------
    def front_line(self, runs: list[tuple[str, bool]], size=None) -> None:
        p = self.paragraph(self.proto.front)
        for text, bold in runs:
            add_run(p, text, bold=bold, size=size)

    def author_block(self, token: str) -> None:
        if token == "BYLINE":
            runs = []
            for i, a in enumerate(AUTHORS):
                if i:
                    runs.append((", ", False))
                runs.append((a["name"], True))
                marks = ",".join(str(n) for n in a["affiliations"]).translate(SUPERSCRIPT)
                runs.append((marks + ("*" if a["corresponding"] else ""), False))
            self.front_line(runs)
        elif token == "AFFILIATIONS":
            for num, text in AFFILIATIONS.items():
                self.front_line([(f"{str(num).translate(SUPERSCRIPT)} {text}", False)], size=18)
        elif token == "CORRESPONDING":
            line = f"* Corresponding author: {CORRESPONDING_EMAIL}"
            if ORCIDS:
                line += "     ORCID: " + "; ".join(f"{n} {o}" for n, o in ORCIDS.items())
            self.front_line([(line, False)], size=18)

    # -- figures, listings, tables ------------------------------------------
    def figure(self, rel_path: str) -> None:
        path = (SOURCE.parent / rel_path).resolve()
        if not path.is_file():
            raise SystemExit(f"Figure not found: {path}. Run the benchmark first.")
        p = self.paragraph(self.proto.figure_caption)   # centred
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Cm(0.35)
        p.paragraph_format.space_after = Cm(0.1)
        run = p.add_run()
        pic = run.add_picture(str(path))
        if pic.width > MAX_FIGURE_WIDTH:              # never enlarge, only shrink
            ratio = MAX_FIGURE_WIDTH / pic.width
            pic.width = MAX_FIGURE_WIDTH
            pic.height = int(pic.height * ratio)

    def listing(self, lines: list[str]) -> None:
        if len(lines) > 25:
            raise SystemExit(f"Listing has {len(lines)} lines; the template allows at most 25.")
        for i, line in enumerate(lines):
            p = self.paragraph(self.proto.listing)
            borders = p._p.pPr.find(qn("w:pBdr"))
            # Frame: top border on first line, bottom border on last line.
            if i > 0:
                top = borders.find(qn("w:top"))
                if top is not None:
                    borders.remove(top)
            if i == len(lines) - 1:
                bottom = copy.deepcopy(borders.find(qn("w:left")))
                bottom.tag = qn("w:bottom")
                borders.append(bottom)
            if i < len(lines) - 1:
                p.paragraph_format.keep_with_next = True
            add_run(p, line if line else " ", size=17, mono=True)   # 8.5 pt
        self.spacer()

    def table(self, rows: list[list[str]]) -> None:
        ncols = len(rows[0])
        tbl = copy.deepcopy(self.proto.table)
        header_tr, body_tr = tbl.findall(qn("w:tr"))[:2]
        header_tc = header_tr.findall(qn("w:tc"))[0]
        body_tc = body_tr.findall(qn("w:tc"))[0]
        for tr in tbl.findall(qn("w:tr")):
            tbl.remove(tr)

        widths = column_widths(rows)
        grid = tbl.find(qn("w:tblGrid"))
        for col in list(grid):
            grid.remove(col)
        for w in widths:
            col = grid.makeelement(qn("w:gridCol"), {qn("w:w"): str(w)})
            grid.append(col)

        # Short tables are kept on one page (no orphaned rows); long ones may
        # break between rows, and the header row repeats (template setting).
        keep_together = sum(len(c) for row in rows for c in row) < KEEP_TABLE_CHARS
        for r, cells in enumerate(rows):
            proto_tr = header_tr if r == 0 else body_tr
            proto_tc = header_tc if r == 0 else body_tc
            tr = copy.deepcopy(proto_tr)
            for tc in tr.findall(qn("w:tc")):
                tr.remove(tc)
            for c in range(ncols):
                tc = copy.deepcopy(proto_tc)
                tc.tcPr.find(qn("w:tcW")).set(qn("w:w"), str(widths[c]))
                p_el = tc.findall(qn("w:p"))[0]
                for extra in tc.findall(qn("w:p"))[1:]:
                    tc.remove(extra)
                for child in list(p_el):
                    if child.tag != qn("w:pPr"):
                        p_el.remove(child)
                text = cells[c] if c < len(cells) else ""
                cell_p = Paragraph(p_el, None)
                add_inline(cell_p, text, size=18, bold=(r == 0))
                if keep_together and r < len(rows) - 1:
                    cell_p.paragraph_format.keep_with_next = True
                tr.append(tc)
            tr_pr = tr.get_or_add_trPr()
            tr_pr.append(tr_pr.makeelement(qn("w:cantSplit"), {}))
            tbl.append(tr)
        self.sect_pr.addprevious(tbl)
        self.spacer()


def column_widths(rows: list[list[str]]) -> list[int]:
    """Share the text width between columns.

    Columns whose longest cell fits on one line in a modest width (numbers,
    short labels) get exactly that width, so they never wrap; the rest of the
    width goes to the long-text columns in proportion to their content.
    """
    ncols = len(rows[0])
    char = 100        # ~ average Arial 9 pt character width in twips
    margin = 260      # cell margins + border
    short_limit = TEXT_WIDTH_TWIPS // 3
    longest = [max((len(r[c]) for r in rows if c < len(r)), default=1) for c in range(ncols)]
    longest_word = [max((len(w) for r in rows if c < len(r) for w in r[c].split()), default=1)
                    for c in range(ncols)]
    need = [n * char + margin for n in longest]
    widths = [0] * ncols
    short, used = [], 0
    for c in sorted(range(ncols), key=lambda c: need[c]):   # narrowest first
        if need[c] <= short_limit and used + need[c] <= 0.7 * TEXT_WIDTH_TWIPS:
            short.append(c)
            used += need[c]
    if sum(need) <= TEXT_WIDTH_TWIPS:               # everything fits on one line
        short = list(range(ncols))
    for c in short:
        widths[c] = need[c]
    rest = [c for c in range(ncols) if c not in short]
    free = TEXT_WIDTH_TWIPS - sum(widths)
    if rest:
        weights = [max(min(longest[c], 60), longest_word[c] + 2) for c in rest]
        for c, w in zip(rest, weights, strict=True):
            widths[c] = int(free * w / sum(weights))
    else:                                           # spread the spare width evenly
        for c in range(ncols):
            widths[c] += free // ncols
    widths[-1] += TEXT_WIDTH_TWIPS - sum(widths)
    return widths


# --------------------------------------------------------------------------
# Markdown reading
# --------------------------------------------------------------------------
CAPTION = re.compile(r"^(Table|Figure|Listing) X\.\w+ ")
IMAGE = re.compile(r"^!\[[^\]]*\]\(([^)]+)\)$")
TOKEN = re.compile(r"^\{\{(\w+)\}\}$")


def neighbour(lines: list[str], i: int, step: int) -> str:
    """Return the nearest non-blank line before (step=-1) or after (step=1) line i."""
    j = i + step
    while 0 <= j < len(lines) and not lines[j].strip():
        j += step
    return lines[j].strip() if 0 <= j < len(lines) else ""


def is_caption(lines: list[str], i: int) -> bool:
    """A caption names its object and sits next to it: tables and listings
    are captioned above, figures below (template rule). A sentence that only
    starts with "Table X.1 ..." is ordinary text."""
    m = CAPTION.match(lines[i].strip())
    if not m:
        return False
    if m.group(1) == "Figure":
        return bool(IMAGE.match(neighbour(lines, i, -1)))
    nxt = neighbour(lines, i, 1)
    return nxt.startswith("|") if m.group(1) == "Table" else nxt.startswith("```")


def fill_tokens(text: str) -> str:
    for key, value in RELEASE.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def split_row(line: str) -> list[str]:
    line = line.strip().strip("|")
    return [c.strip() for c in line.split("|")]


def renumber(text: str) -> str:
    """Replace the chapter placeholder 'X' if a real chapter number is set."""
    if CHAPTER_NUMBER == "X":
        return text
    text = re.sub(r"\bX\.(?=\d)", CHAPTER_NUMBER + ".", text)
    return text.replace("Chapter X.", f"Chapter {CHAPTER_NUMBER}.")


def build(template: Path = TEMPLATE, source: Path = SOURCE, output: Path = OUTPUT) -> Path:
    if not template.is_file():
        raise SystemExit(f"Template not found: {template}\n"
                         "Copy the course template to templates/Book_Chapter_Template.docx.")
    text = source.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)          # source comments
    text = text.replace("\\*", ESC_STAR).replace("\\|", ESC_PIPE)
    text = renumber(fill_tokens(text))
    lines = text.splitlines()

    b = ChapterBuilder(template)
    in_refs = False
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):                         # code listing
            j = i + 1
            while not lines[j].strip().startswith("```"):
                j += 1
            b.listing([unescape(x.rstrip()) for x in lines[i + 1:j]])
            i = j + 1
            continue
        if stripped.startswith("|"):                           # table
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = split_row(lines[i])
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in row):
                    rows.append(row)
                i += 1
            b.table(rows)
            continue
        if m := TOKEN.match(stripped):
            b.author_block(m.group(1))
        elif stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            title = stripped[level:].strip()
            b.heading(title, level)
            in_refs = title == "References"
        elif m := IMAGE.match(stripped):
            b.figure(m.group(1))
        elif is_caption(lines, i):
            b.caption(stripped)
        elif stripped.startswith("- "):
            b.bullet(stripped[2:])
        elif stripped.startswith("Repository:"):
            b.front_line([(unescape(stripped), False)], size=18)
        elif in_refs:
            b.reference(stripped)
        else:
            b.body_text(stripped)
        i += 1

    output.parent.mkdir(parents=True, exist_ok=True)
    b.doc.core_properties.title = "KalkanAI: A Turkish-Aware, Layered Prompt-Injection Firewall"
    b.doc.core_properties.author = ", ".join(a["name"] for a in AUTHORS)
    b.doc.save(str(output))
    return output


# --------------------------------------------------------------------------
# Optional PDF export (to check the page count)
# --------------------------------------------------------------------------
def export_pdf(docx_path: Path) -> Path:
    pdf = docx_path.with_suffix(".pdf")
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir",  # nosec B603
                        str(docx_path.parent), str(docx_path)], check=True)
        return pdf
    if sys.platform == "win32":                                # Microsoft Word via COM
        script = (
            "$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
            f"$d = $w.Documents.Open('{docx_path}', $false, $true); "
            f"$d.ExportAsFixedFormat('{pdf}', 17); "
            "Write-Output ('pages=' + $d.ComputeStatistics(2) + "
            "' words=' + $d.ComputeStatistics(0)); "
            "$d.Close($false); $w.Quit()"
        )
        out = subprocess.run(["powershell", "-NoProfile", "-Command", script],  # nosec B603 B607
                             check=True, capture_output=True, text=True)
        print(out.stdout.strip())
        return pdf
    raise SystemExit("No PDF converter found (install LibreOffice or open the .docx in Word).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pdf", action="store_true", help="also export a PDF")
    args = parser.parse_args()
    print("Byline:", byline())
    out = build()
    print("Wrote", out.relative_to(ROOT))
    if args.pdf:
        print("Wrote", export_pdf(out).relative_to(ROOT))
