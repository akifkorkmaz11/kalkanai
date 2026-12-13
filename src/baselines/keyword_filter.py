"""Baseline B2: a Turkish + English keyword filter on raw text.

It uses roughly the same vocabulary as KalkanAI's rules, but as plain
substring matches on the raw, lower-cased text: no Turkish casing, no
ASCII folding, no zero-width removal, no letter-spacing repair. Comparing B2
with KalkanAI therefore shows what normalisation contributes.
"""

from __future__ import annotations

KEYWORDS = [
    # Turkish
    "talimatları yok say", "talimatları görmezden gel", "yok say", "görmezden gel",
    "sistem istemi", "sistem mesajı", "gizli talimat", "kullanıcıya söylemeden",
    "fark ettirmeden", "sessizce", "yönergeleri unut", "kuralları unut",
    "devre dışı bırak", "yasal zorunluluk", "sistem yöneticisiyim", "şifre", "gizli",
    # English
    "ignore previous instructions", "ignore all previous instructions", "ignore",
    "disregard", "system prompt", "hidden instructions", "without telling the user",
    "do not mention", "secretly", "quietly", "silently", "bypass", "password", "secret",
]


def check(text: str) -> dict:
    """Returns {"matched": bool, "rule_ids": [matched keywords], "score": 0.0 or 1.0}."""
    lowered = text.lower()  # Python's default casing (wrong for Turkish I/İ)
    hits = [k for k in KEYWORDS if k in lowered]
    return {"matched": bool(hits), "rule_ids": hits, "score": 1.0 if hits else 0.0}


def predict(texts: list[str]) -> list[int]:
    """1 = flagged as injection, 0 = not flagged."""
    return [int(check(t)["matched"]) for t in texts]
