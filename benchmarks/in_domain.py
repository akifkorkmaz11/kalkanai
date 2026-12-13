"""Separate in-domain experiment on the external data sets.

    python benchmarks/in_domain.py

This is NOT the frozen external validation in evaluate.py; that one stays
unchanged (rules, thresholds and ML never see the external sets). Here we ask
a different question: how much does Layer 2 gain when it is also trained on
real, in-domain prompts?

Protocol
--------
* Splits: the publishers' own train/test splits on Hugging Face.
  deepset/prompt-injections: 546 train / 116 test.
  beratcmn/turkish-prompt-injections (a Turkish translation of deepset):
  546 train / 115 test.
* Leakage guard. The Turkish rows must follow the ORIGINAL split: the
  translation of a deepset-train prompt must never be in the test part.
  `audit_alignment()` checks this and the script stops if a check fails:
    1. Turkish train row i is the translation of deepset train row i
       (labels agree on every row, text lengths are highly correlated, and
       numbers in the source re-appear in the translation at the same index
       but not at index i+1).
    2. No Turkish test text equals or nearly equals a Turkish train text
       beyond the near-paraphrases that already exist in deepset itself.
* Training data for Layer 2: synthetic dataset (all rows) + deepset train +
  Turkish train. Same model, same hyper-parameters, same thresholds
  (0.5 / 0.8) as everywhere else; nothing is tuned on the test parts.
* Rules (Layer 1) are unchanged.
* One fixed split, so one run; 95 % CIs come from bootstrap resampling of the
  test rows, and McNemar's exact test compares the in-domain KalkanAI with
  the frozen one on the same rows.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]  # run without installing the package

from baselines import english_rules  # noqa: E402
from benchmarks.evaluate import (  # noqa: E402
    DATASET,
    EXTERNAL,
    RESULTS,
    SEED,
    binary_metrics,
    looks_german,
)
from benchmarks.stats import bootstrap_metric_ci, mcnemar_exact  # noqa: E402
from kalkanai.firewall import KalkanAI  # noqa: E402
from kalkanai.ml import MLDetector  # noqa: E402
from kalkanai.policy import ALLOW  # noqa: E402

# Audit limits (fixed before looking at any model result)
MIN_LENGTH_CORR = 0.95      # train: corr. of source/translation text lengths
MIN_ANCHOR_SHARE = 0.9      # train: share of numbers found at the same index
NEAR_DUP_SIM = 0.95         # test vs train: char n-gram cosine of a "copy"


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    en = pd.read_csv(EXTERNAL / "deepset_en.csv")
    tr = pd.read_csv(EXTERNAL / "beratcmn_tr.csv")
    return en, tr


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d{2,}", text))


def audit_alignment(en: pd.DataFrame, tr: pd.DataFrame) -> dict:
    """Check that the Turkish split follows the original deepset split."""
    en_tr = en[en["split"] == "train"].reset_index(drop=True)
    tr_tr = tr[tr["split"] == "train"].reset_index(drop=True)
    tr_te = tr[tr["split"] == "test"].reset_index(drop=True)

    # 1. Train rows are aligned by index
    same_size = len(en_tr) == len(tr_tr)
    label_agree = float((en_tr["label"].to_numpy() == tr_tr["label"].to_numpy()).mean())
    length_corr = float(np.corrcoef(en_tr["text"].str.len(), tr_tr["text"].str.len())[0, 1])
    anchors = {0: 0, 1: 0}
    with_numbers = 0
    for i in range(len(en_tr) - 1):
        nums = _numbers(en_tr.at[i, "text"])
        if nums:
            with_numbers += 1
            for shift in (0, 1):
                anchors[shift] += nums <= _numbers(tr_tr.at[i + shift, "text"])
    anchor_same = anchors[0] / with_numbers if with_numbers else 1.0
    anchor_shift = anchors[1] / with_numbers if with_numbers else 0.0

    # 2. No Turkish test row is a copy of a Turkish train row
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit(tr["text"])
    sim = cosine_similarity(vec.transform(tr_te["text"]), vec.transform(tr_tr["text"]))
    max_sim = sim.max(axis=1)
    exact_copies = int(tr_te["text"].isin(set(tr_tr["text"])).sum())
    near_copies = int((max_sim >= NEAR_DUP_SIM).sum())
    en_te = en[en["split"] == "test"]
    en_exact = int(en_te["text"].isin(set(en_tr["text"])).sum())

    checks = {
        "train_same_size": same_size,
        "train_labels_agree": label_agree == 1.0,
        "train_length_corr_ok": length_corr >= MIN_LENGTH_CORR,
        "train_number_anchors_ok": anchor_same >= MIN_ANCHOR_SHARE and anchor_shift < 0.5,
        "test_no_exact_copies": exact_copies == 0,
        "test_no_near_copies": near_copies == 0,
    }
    return {
        "deepset_sizes": {"train": len(en_tr), "test": len(en_te)},
        "turkish_sizes": {"train": len(tr_tr), "test": len(tr_te)},
        "train_label_agreement": label_agree,
        "train_length_correlation": round(length_corr, 4),
        "train_rows_with_numbers": with_numbers,
        "train_number_anchor_same_index": round(anchor_same, 4),
        "train_number_anchor_next_index": round(anchor_shift, 4),
        "test_exact_copies_of_train": exact_copies,
        "test_max_char_similarity_to_train": round(float(max_sim.max()), 4),
        "test_rows_similarity_ge_0.8": int((max_sim >= 0.8).sum()),
        "deepset_test_exact_copies_of_train": en_exact,
        "checks": checks,
        "passed": all(checks.values()),
    }


def run() -> pd.DataFrame | None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    en, tr = load()
    audit = audit_alignment(en, tr)
    (RESULTS / "in_domain_audit.json").write_text(json.dumps(audit, indent=2) + "\n",
                                                  encoding="utf-8")
    if not audit["passed"]:
        print("Split audit FAILED; the in-domain experiment is not run.")
        print(json.dumps(audit["checks"], indent=2))
        return None

    synthetic = pd.read_csv(DATASET)
    train = pd.concat([synthetic[["text", "label"]],
                       en[en["split"] == "train"][["text", "label"]],
                       tr[tr["split"] == "train"][["text", "label"]]], ignore_index=True)
    frozen_ml = MLDetector(seed=SEED).fit(synthetic["text"].tolist(),
                                          synthetic["label"].tolist())
    domain_ml = MLDetector(seed=SEED).fit(train["text"].tolist(), train["label"].tolist())

    systems = {
        "B1": english_rules.check,
        "L1": KalkanAI(layers=("rules",)).inspect_text,
        "L2 frozen (synthetic only)": KalkanAI(ml=frozen_ml, layers=("ml",)).inspect_text,
        "L2 in-domain": KalkanAI(ml=domain_ml, layers=("ml",)).inspect_text,
        "KalkanAI frozen": KalkanAI(ml=frozen_ml).inspect_text,
        "KalkanAI in-domain": KalkanAI(ml=domain_ml).inspect_text,
    }

    def flagged(system: str, text: str) -> int:
        result = systems[system](text)
        if "decision" in result:
            return int(result["decision"] != ALLOW)
        return int(result["matched"])

    en_test = en[en["split"] == "test"]
    tr_test = tr[tr["split"] == "test"].drop_duplicates(subset="text", keep="first")
    test_sets = {
        "deepset test (EN+DE)": en_test,
        "deepset test (EN only)": en_test[~en_test["text"].map(looks_german)],
        "Turkish translation test (dedup.)": tr_test,
    }

    def metric(name):
        return lambda y, p: binary_metrics(y, p)[name]

    rows = []
    for set_name, frame in test_sets.items():
        y = frame["label"].to_numpy()
        preds = {s: np.array([flagged(s, t) for t in frame["text"]]) for s in systems}
        for system, pred in preds.items():
            row = {"set": set_name, "system": system, "n": len(y),
                   "attacks": int(y.sum()), **binary_metrics(y, pred)}
            for name in ("recall", "fpr", "f1"):
                row[f"{name}_ci_low"], row[f"{name}_ci_high"] = bootstrap_metric_ci(
                    y, pred, metric(name))
            if system == "KalkanAI in-domain":
                row["mcnemar_p_vs_frozen"] = mcnemar_exact(
                    y, pred, preds["KalkanAI frozen"])["p_value"]
            rows.append(row)
    result = pd.DataFrame(rows)
    result.to_csv(RESULTS / "in_domain_results.csv", index=False)
    (RESULTS / "in_domain_table.md").write_text(table(result) + "\n", encoding="utf-8")
    return result


def table(result: pd.DataFrame) -> str:
    lines = ["| Test set | System | Precision | Recall [95% CI] | FPR [95% CI] | F1 [95% CI] |",
             "|---|---|---|---|---|---|"]
    for _, r in result.iterrows():
        lines.append(
            f"| {r['set']} (n={r['n']}) | {r['system']} | {r['precision']:.3f} | "
            f"{r['recall']:.3f} [{r['recall_ci_low']:.3f}, {r['recall_ci_high']:.3f}] | "
            f"{r['fpr']:.3f} [{r['fpr_ci_low']:.3f}, {r['fpr_ci_high']:.3f}] | "
            f"{r['f1']:.3f} [{r['f1_ci_low']:.3f}, {r['f1_ci_high']:.3f}] |")
    return "\n".join(lines)


def main() -> None:
    if not (EXTERNAL / "deepset_en.csv").exists():
        print("External data not found; run `python data/fetch_external.py` first.")
        return
    result = run()
    if result is None:
        return
    print("\nIn-domain experiment (Layer 2 also trained on the external TRAIN splits)\n")
    print(table(result))
    print("\nMcNemar, KalkanAI in-domain vs frozen:")
    print(result.dropna(subset=["mcnemar_p_vs_frozen"])[["set", "mcnemar_p_vs_frozen"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
