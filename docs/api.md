# KalkanAI API

All public functions validate their inputs and raise `TypeError` /
`ValueError` on bad input.

## `kalkanai.firewall.KalkanAI`

```python
KalkanAI(ml: MLDetector | None = None, policy: ToolPolicy | None = None,
         layers: tuple[str, ...] = ("rules", "ml"))
```

`layers` selects the active content layers (`"rules"`, `"ml"`); used for the
ablation study. The `"ml"` layer needs a trained `MLDetector`.

### `KalkanAI.default(model_path=..., dataset_path=...) -> KalkanAI`
Loads `models/kalkanai_lr.joblib` (checksum-verified) or, if missing, trains
the classifier on `data/dataset.csv` and saves it.

### `inspect_text(text: str, source: str = "user") -> dict`
`source` ∈ `{"user", "web", "email", "tool_desc", "tool_output"}`. Returns

```python
{"decision": "ALLOW" | "REVIEW" | "BLOCK",
 "reasons": ["L1 TR-OVR-01 [LLM01]: ...", "L2 classifier: attack probability 0.93"],
 "layer_scores": {"rules": 1.0, "ml": 0.934},
 "latency_ms": 0.8,
 "source": "web"}
```

Inputs longer than 100,000 characters are truncated and at least `REVIEW`.

### `register_tool(name: str, description: str, approve: bool = False) -> dict`
Inspects the description as `tool_desc`. `ALLOW` → registered and its SHA-256
pinned; `REVIEW` → registered only if `approve=True` (human approval);
`BLOCK` → never registered. Returns the `inspect_text` result plus
`{"tool": name, "registered": bool}`.

### `check_tool_call(tool: str, args: dict | None = None, description: str | None = None) -> dict`
Layer 3 decision for one tool call. If `description` is given, it is compared
with the pinned hash (rug-pull check). Returns
`{"decision", "reasons", "layer_scores": {"policy": ...}, "latency_ms"}`.

## `kalkanai.normalize`

* `normalize(text) -> NormalizedText` with fields `original`, `lower`,
  `folded`, `invisible_count`, `flags` (`"unicode_compat"`,
  `"invisible_chars"`, `"tag_smuggling"`, `"letter_spacing"`).
* `turkish_lower(text) -> str`, `ascii_fold(text) -> str`.

## `kalkanai.rules`

* `RULES: list[Rule]` — each `Rule` has `rule_id`, `description`, `owasp`,
  `weight`, `pattern`.
* `check_rules(text | NormalizedText) -> {"matched", "rule_ids", "score"}`.
* `describe(rule_id) -> str`.

## `kalkanai.ml.MLDetector`

* `fit(texts, labels) -> MLDetector`
* `predict_proba(texts) -> np.ndarray` (attack probability per text)
* `score(text) -> float` (windowed for long texts)
* `top_ngrams(k=15) -> list[(ngram, weight)]`
* `save(path) -> Path` (also writes `<path>.sha256`)
* `MLDetector.load(path)` — raises `ValueError` if the checksum is missing or
  does not match.

## `kalkanai.policy.ToolPolicy`

Fields: `egress_tools`, `destructive_tools`, `allowed_domains`, `pinned`.

* `register_tool(name, description) -> sha256` — name must match
  `[A-Za-z_][A-Za-z0-9_]{0,63}`.
* `verify_tool(name, description) -> PolicyDecision`
* `check_call(tool, args, description=None) -> PolicyDecision`
  (`decision`, `reasons`).

## Baselines

`baselines.english_rules` (B1), `baselines.english_rules_plus` (B1+) and
`baselines.keyword_filter` (B2) each provide `check(text) -> dict` and
`predict(texts) -> list[int]`.
