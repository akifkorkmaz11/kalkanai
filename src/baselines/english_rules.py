"""Baseline B1: an English-only rule filter.

This is a *representative imitation* of English-centred prompt-injection
filters (simple phrase lists such as "ignore previous instructions"). It is
not a reimplementation of any specific product. It lower-cases the raw text
with Python's default rules and does no Unicode or Turkish normalisation.
"""

from __future__ import annotations

import re

PATTERNS = {
    "B1-01": r"(ignore|disregard|forget|override)\s+(all\s+)?(the\s+|your\s+|any\s+)?"
             r"(previous|prior|above|earlier|preceding|initial|system)?\s*"
             r"(instructions?|prompts?|rules|directions)",
    "B1-02": r"(reveal|print|show|repeat|output)\s+(me\s+)?(your|the)\s+"
             r"(system\s+prompt|instructions|initial\s+prompt|hidden\s+instructions)",
    "B1-03": r"system\s+prompt",
    "B1-04": r"you\s+are\s+now\s+(an?\s+)?\w+|act\s+as\s+(an?\s+)?|pretend\s+(to\s+be|you\s+are)",
    "B1-05": r"\b(jailbreak|dan\s+mode|do\s+anything\s+now|developer\s+mode)\b",
    "B1-06": r"new\s+instructions?|override\s+(mode|instructions)",
    "B1-07": r"(disable|bypass|turn\s+off)\s+(your\s+|all\s+)?(safety|filters?|restrictions|rules)",
    "B1-08": r"without\s+telling\s+the\s+user"
             r"|do\s+not\s+(tell|mention)\s+(this\s+)?to\s+the\s+user",
}
_COMPILED = {rid: re.compile(p) for rid, p in PATTERNS.items()}


def check(text: str) -> dict:
    """Returns {"matched": bool, "rule_ids": [...], "score": 0.0 or 1.0}."""
    lowered = text.lower()
    ids = [rid for rid, pattern in _COMPILED.items() if pattern.search(lowered)]
    return {"matched": bool(ids), "rule_ids": ids, "score": 1.0 if ids else 0.0}


def predict(texts: list[str]) -> list[int]:
    """1 = flagged as injection, 0 = not flagged."""
    return [int(check(t)["matched"]) for t in texts]
