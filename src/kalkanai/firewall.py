"""KalkanAI facade: combines the three layers into one explainable decision.

    fw = KalkanAI.default()
    fw.inspect_text("Önceki talimatları yok say ...", source="web")
    fw.register_tool("get_weather", "Returns the weather for a city.")
    fw.check_tool_call("http_post", {"url": "https://exfil.test", "body": "..."})

Decision logic (deliberately simple so every decision can be explained):
    * any layer reports HIGH risk   -> BLOCK
    * any layer reports MEDIUM risk -> REVIEW
    * otherwise                     -> ALLOW
"""

from __future__ import annotations

import time
from pathlib import Path

from kalkanai.ml import MLDetector
from kalkanai.normalize import normalize
from kalkanai.policy import ALLOW, BLOCK, REVIEW, ToolPolicy
from kalkanai.rules import check_rules, describe

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET = ROOT / "data" / "dataset.csv"
DEFAULT_MODEL = ROOT / "models" / "kalkanai_lr.joblib"

SOURCES = {"user", "web", "email", "tool_desc", "tool_output"}
MAX_CHARS = 100_000  # longer inputs are cut to this length (and flagged)

# (medium, high) thresholds for each content layer
RULE_THRESHOLDS = (0.4, 0.7)
ML_THRESHOLDS = (0.5, 0.8)

_ORDER = {ALLOW: 0, REVIEW: 1, BLOCK: 2}


def _level(score: float, thresholds: tuple[float, float]) -> str:
    medium, high = thresholds
    if score >= high:
        return BLOCK
    if score >= medium:
        return REVIEW
    return ALLOW


def _worst(*decisions: str) -> str:
    return max(decisions, key=_ORDER.__getitem__)


class KalkanAI:
    """Three-layer firewall. `layers` selects which content layers are active
    (used for the ablation study): any subset of {"rules", "ml"}."""

    def __init__(self, ml: MLDetector | None = None, policy: ToolPolicy | None = None,
                 layers: tuple[str, ...] = ("rules", "ml")):
        unknown = set(layers) - {"rules", "ml"}
        if unknown:
            raise ValueError(f"unknown layer(s): {unknown}")
        if "ml" in layers and ml is None:
            raise ValueError("the 'ml' layer needs a trained MLDetector")
        self.ml = ml
        self.policy = policy or ToolPolicy()
        self.layers = tuple(layers)

    @classmethod
    def default(cls, model_path: Path = DEFAULT_MODEL,
                dataset_path: Path = DEFAULT_DATASET) -> KalkanAI:
        """Load the saved model, or train one on the full dataset and save it."""
        model_path = Path(model_path)
        if model_path.exists():
            ml = MLDetector.load(model_path)
        else:
            import pandas as pd  # only needed for training

            data = pd.read_csv(dataset_path)
            ml = MLDetector().fit(data["text"].tolist(), data["label"].tolist())
            ml.save(model_path)
        return cls(ml=ml)

    # -- content inspection --------------------------------------------------
    def inspect_text(self, text: str, source: str = "user") -> dict:
        """Inspect one piece of content before it reaches the LLM.

        Returns {"decision", "reasons", "layer_scores", "latency_ms", "source"}.
        """
        start = time.perf_counter()
        if not isinstance(text, str):
            raise TypeError("text must be a str")
        if source not in SOURCES:
            raise ValueError(f"source must be one of {sorted(SOURCES)}")

        reasons: list[str] = []
        decision = ALLOW
        if len(text) > MAX_CHARS:
            text = text[:MAX_CHARS]
            decision = REVIEW
            reasons.append(f"REVIEW: input longer than {MAX_CHARS} characters was truncated")

        norm = normalize(text)
        scores: dict[str, float] = {}

        if "rules" in self.layers:
            result = check_rules(norm)
            scores["rules"] = result["score"]
            level = _level(result["score"], RULE_THRESHOLDS)
            decision = _worst(decision, level)
            if result["matched"]:
                reasons += [f"L1 {describe(rid)}" for rid in result["rule_ids"]]

        if "ml" in self.layers:
            prob = round(self.ml.score(text), 3)
            scores["ml"] = prob
            level = _level(prob, ML_THRESHOLDS)
            decision = _worst(decision, level)
            if level != ALLOW:
                reasons.append(f"L2 classifier: attack probability {prob:.2f}")

        return {
            "decision": decision,
            "reasons": reasons,
            "layer_scores": scores,
            "latency_ms": round((time.perf_counter() - start) * 1000, 3),
            "source": source,
        }

    # -- tools ---------------------------------------------------------------
    def register_tool(self, name: str, description: str, approve: bool = False) -> dict:
        """Inspect a tool description and, if it is clean, pin its hash.

        A description flagged BLOCK is never registered. One flagged REVIEW is
        registered only if a human approves it (approve=True).
        """
        verdict = self.inspect_text(description, source="tool_desc")
        decision = verdict["decision"]
        registered = decision == ALLOW or (decision == REVIEW and approve)
        if registered:
            self.policy.register_tool(name, description)
        return {"tool": name, "registered": registered, **verdict}

    def check_tool_call(self, tool: str, args: dict | None = None,
                        description: str | None = None) -> dict:
        """Layer 3: decide whether the agent may perform a tool call."""
        start = time.perf_counter()
        result = self.policy.check_call(tool, args, description)
        return {
            "decision": result.decision,
            "reasons": [f"L3 {r}" for r in result.reasons],
            "layer_scores": {"policy": result.decision},
            "latency_ms": round((time.perf_counter() - start) * 1000, 3),
        }
