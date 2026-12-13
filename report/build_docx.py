"""Build report/KalkanAI_Chapter.docx from report/chapter.md using the
book-chapter template (templates/Book_Chapter_Template.docx).
The template is not part of the repository (templates/ is git-ignored);
place your own copy there before building.

The full builder is implemented in Stage 6. Author details live ONLY in the
AUTHOR CONFIG block below, so they can be changed in one place.
"""

from __future__ import annotations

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


def byline() -> str:
    """Return the author line, e.g. 'Akif Korkmaz¹, Şeref Sağıroğlu¹*'."""
    sup = str.maketrans("0123456789,", "⁰¹²³⁴⁵⁶⁷⁸⁹˒")
    parts = []
    for a in AUTHORS:
        marks = ",".join(str(i) for i in a["affiliations"]).translate(sup)
        parts.append(a["name"] + marks + ("*" if a["corresponding"] else ""))
    return ", ".join(parts)


if __name__ == "__main__":
    print("Byline:", byline())
    print("The .docx builder is implemented in Stage 6.")
