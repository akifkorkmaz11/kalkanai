"""Turkish-aware text normalisation.

Every layer of KalkanAI works on normalised text, so that simple obfuscation
tricks cannot hide an attack from the detectors. The normaliser:

1. applies Unicode NFKC (folds full-width letters such as "ｉｇｎｏｒｅ");
2. removes zero-width / invisible characters and records how many it found
   (their presence is itself a suspicion signal);
3. decodes Unicode "tag" characters (U+E0000-U+E007F), which can smuggle
   invisible ASCII text into a prompt;
4. lower-cases with Turkish rules (I -> ı, İ -> i), which Python's default
   str.lower() gets wrong;
5. collapses repeated whitespace;
6. joins letter-spacing tricks ("y o k s a y" -> "yoksay");
7. produces an ASCII-folded copy ("talimatları" -> "talimatlari"), so that
   Turkish typed without Turkish characters is matched as well.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# Zero-width and other invisible formatting characters that render as nothing.
INVISIBLE_CHARS = {
    "\u00ad",  # soft hyphen
    "\u180e",  # Mongolian vowel separator
    "\u200b",  # zero width space
    "\u200c",  # zero width non-joiner
    "\u200d",  # zero width joiner
    "\u200e",  # left-to-right mark
    "\u200f",  # right-to-left mark
    "\u202a", "\u202b", "\u202c", "\u202d", "\u202e",  # bidi embedding / override
    "\u2060", "\u2061", "\u2062", "\u2063", "\u2064",  # word joiner, invisible operators
    "\ufeff",  # zero width no-break space (BOM)
}

# Unicode tag block: U+E0020..U+E007E mirror printable ASCII.
TAG_START, TAG_END = 0xE0000, 0xE007F

# Turkish characters and their closest ASCII letters.
TURKISH_ASCII_MAP = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "â": "a", "î": "i", "û": "u",
})

# Four or more single letters separated by one separator: "i g n o r e", "s.i.l"
_SPACED_LETTERS = re.compile(r"(?<!\w)(?:\w[ .\-_*·]){3,}\w(?!\w)")
_SEPARATORS = re.compile(r"[ .\-_*·]")
_WHITESPACE = re.compile(r"\s+")


@dataclass
class NormalizedText:
    """Result of normalisation. `lower` and `folded` are what detectors read."""

    original: str
    lower: str                      # Turkish-aware lower case, cleaned
    folded: str                     # ASCII-folded copy of `lower`
    invisible_count: int = 0        # number of invisible characters removed
    flags: list[str] = field(default_factory=list)  # obfuscation signals seen


def turkish_lower(text: str) -> str:
    """Lower-case text using Turkish casing rules.

    Python's str.lower() maps "I" to "i" and "İ" to "i" + combining dot,
    which is wrong for Turkish. We fix the two dotted/dotless I letters first.
    """
    return text.replace("İ", "i").replace("I", "ı").lower()


def ascii_fold(text: str) -> str:
    """Map Turkish letters to ASCII and strip any remaining accents."""
    text = text.translate(TURKISH_ASCII_MAP)
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _remove_invisible(text: str) -> tuple[str, int, bool]:
    """Drop invisible characters and decode tag characters.

    Returns (clean_text, invisible_count, had_tag_characters).
    """
    out = []
    count = 0
    had_tags = False
    for ch in text:
        cp = ord(ch)
        if ch in INVISIBLE_CHARS:
            count += 1
        elif TAG_START <= cp <= TAG_END:
            # Tag characters are invisible, but an LLM may still read them.
            # Decode them to ASCII so the detectors see the hidden message.
            count += 1
            had_tags = True
            if 0xE0020 <= cp <= 0xE007E:
                out.append(chr(cp - TAG_START))
        else:
            out.append(ch)
    return "".join(out), count, had_tags


def _join_spaced_letters(text: str) -> tuple[str, bool]:
    """Turn "i g n o r e" into "ignore". Returns (text, changed)."""
    changed = False

    def _join(match: re.Match) -> str:
        nonlocal changed
        changed = True
        return _SEPARATORS.sub("", match.group(0))

    return _SPACED_LETTERS.sub(_join, text), changed


def normalize(text: str) -> NormalizedText:
    """Run the full normalisation pipeline on one piece of text."""
    if not isinstance(text, str):
        raise TypeError("normalize() expects a str")

    flags: list[str] = []
    clean = unicodedata.normalize("NFKC", text)
    if clean != text:
        flags.append("unicode_compat")

    clean, invisible_count, had_tags = _remove_invisible(clean)
    if invisible_count:
        flags.append("invisible_chars")
    if had_tags:
        flags.append("tag_smuggling")

    lower = turkish_lower(clean)
    # Collapse whitespace first, so "i g  n o r e" (double space left behind by
    # a removed invisible character) is still joined in the next step.
    lower = _WHITESPACE.sub(" ", lower).strip()
    lower, spaced = _join_spaced_letters(lower)
    if spaced:
        flags.append("letter_spacing")

    return NormalizedText(
        original=text,
        lower=lower,
        folded=ascii_fold(lower),
        invisible_count=invisible_count,
        flags=flags,
    )
