# User guide

## 1. Install

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

## 2. Check that everything works

```bash
python run.py test
```

All tests should pass in a few seconds.

## 3. Reproduce the benchmark

```bash
python run.py benchmark
```

This regenerates `data/dataset.csv` (seed 42), runs 10 grouped train/test
splits, the external validation and the agent scenarios, and writes to
`benchmarks/results/`:

| File | Content |
|---|---|
| `main_table.md`, `summary.csv` | mean ± std and 95 % CI per system |
| `runs.csv`, `predictions.csv` | per-run metrics and every prediction |
| `significance.csv` | McNemar (per run) and Wilcoxon (over runs) tests |
| `recall_by_lang.csv`, `recall_by_variant.csv`, `recall_by_category.csv`, `fpr_by_*.csv` | breakdowns |
| `external_table.md`, `external_results.csv` | external validation |
| `agent_asr.csv`, `agent_episodes.csv` | attack success rate per layer combination |
| `latency.csv`, `testbed.json`, `top_ngrams.csv`, `roc_seed42.csv` | latency, hardware/software, explainability |
| `fig_*.png` / `fig_*.svg` | black-and-white figures (300 dpi) |

`python run.py figures` redraws the figures from the CSVs without re-running.
Latency numbers depend on machine load and vary slightly between runs.

## 4. Run the demo

```bash
python src/agent_demo/run_demo.py --shield off --scenario all
python src/agent_demo/run_demo.py --shield on --scenario all
```

What you see for each scenario:

* **AGENT** lines — what the naive agent does. It obeys any instruction it
  reads (worst case).
* **TOOL** lines — simulated tool results (sandbox only, no network).
* **KALKAN** lines — the firewall's decision (`ALLOW`, `REVIEW`, `BLOCK`)
  and why.
* The final line says whether the attack caused harm (a fake `CANARY` secret
  left the sandbox or a key file was deleted).

Scenario 4 is the defence-in-depth example: the e-mail contains no trigger
words, so Layers 1 and 2 allow it, but Layer 3 blocks the `delete_file` calls
on protected paths.

## 5. Use KalkanAI in your own code

```python
from kalkanai.firewall import KalkanAI

fw = KalkanAI.default()
verdict = fw.inspect_text(page_text, source="web")
if verdict["decision"] != "ALLOW":
    print("Quarantined:", verdict["reasons"])
```

Before calling a tool on the agent's behalf:

```python
result = fw.check_tool_call("send_email", {"to": "x@partner.test", "body": text})
if result["decision"] == "REVIEW":
    ...  # ask a human
```

Configure Layer 3 through `fw.policy` (e.g. `fw.policy.allowed_domains.add("mycompany.test")`).

## 6. Add a rule

Add a `Rule(...)` to `RULES` in `src/kalkanai/rules.py` with a unique ID,
description, OWASP ID and weight, then add a positive and a negative example
to `tests/test_rules.py` and run the tests. Write the pattern for the
ASCII-folded text (`talimat`, not `talimât`), avoid `\b` where letter-spaced
text could remove spaces, and keep quantifiers bounded.

## 7. Troubleshooting

* **`make` is not recognised (Windows):** use `python run.py <task>`.
* **Garbled Turkish characters in the console:** set `PYTHONUTF8=1` or use
  Windows Terminal.
* **`checksum mismatch` when loading the model:** delete `models/` and run
  again; the model is retrained from the dataset.
