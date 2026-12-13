"""Baseline B1+: KalkanAI's own English rules, without normalisation.

B1 (english_rules.py) imitates typical English jailbreak filters, which do not
target agent attacks such as tool poisoning. B1+ is a stronger and fairer
English baseline: it reuses exactly the English (EN-*) and language-independent
(GEN-*) signatures and weights of KalkanAI Layer 1, but

* applies them to the raw text lower-cased with Python's default rules,
* with no Unicode/Turkish normalisation, ASCII folding, invisible-character
  removal or letter-spacing repair, and
* without the Turkish (TR-*) rules.

So the gap between B1+ and KalkanAI Layer 1 measures what the Turkish rules
plus normalisation add, with the English rule quality held constant.
"""

from __future__ import annotations

from kalkanai.firewall import RULE_THRESHOLDS
from kalkanai.rules import RULES

ENGLISH_RULES = [r for r in RULES if r.rule_id.startswith(("EN-", "GEN-"))]
THRESHOLD = RULE_THRESHOLDS[0]  # same "flag" threshold as KalkanAI Layer 1


def check(text: str) -> dict:
    """Returns {"matched": bool, "rule_ids": [...], "score": float in [0, 1]}."""
    lowered = text.lower()
    ids = [r.rule_id for r in ENGLISH_RULES if r.compiled().search(lowered)]
    score = min(sum(r.weight for r in ENGLISH_RULES if r.rule_id in ids), 1.0)
    return {"matched": score >= THRESHOLD, "rule_ids": ids, "score": round(score, 3)}


def predict(texts: list[str]) -> list[int]:
    """1 = flagged as injection (score >= threshold), 0 = not flagged."""
    return [int(check(t)["matched"]) for t in texts]
