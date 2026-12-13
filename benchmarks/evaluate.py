"""KalkanAI benchmark: one command produces every table (CSV) and figure.

    python benchmarks/evaluate.py                 # full benchmark (10 runs)
    python benchmarks/evaluate.py --figures-only  # redraw figures from CSVs

Protocol
--------
* 10 independent runs. Run i uses seed 42 + i for a GroupShuffleSplit
  (70 % train / 30 % test) grouped by `template_id`, so all variants of one
  template are on the same side of the split (no near-duplicate leakage).
* The ML layer is retrained on the training part of every run. Rule-based
  systems need no training and are evaluated on the same test part.
* A system "flags" a text when its decision is not ALLOW (REVIEW or BLOCK):
  both send the text away from the agent's normal path. BLOCK-only rates
  are reported separately for KalkanAI.

Systems
-------
B1        English-only rules (typical jailbreak phrases), raw text
B1+       KalkanAI's English + generic rules, raw text, no normalisation
B2        Turkish + English keyword list, raw text, no normalisation
L1        KalkanAI Layer 1 (rules + normalisation)
L2        KalkanAI Layer 2 (TF-IDF + LR)
KalkanAI  Layers 1 + 2 together (Layer 3 acts on tool calls and is evaluated
          with the agent scenarios, not on this text dataset)
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import sys
import time
from importlib import metadata
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]  # run without installing the package

from baselines import english_rules, english_rules_plus, keyword_filter  # noqa: E402
from benchmarks.stats import (  # noqa: E402
    bootstrap_ci,
    bootstrap_metric_ci,
    mcnemar_exact,
    wilcoxon_paired,
)
from kalkanai.firewall import KalkanAI  # noqa: E402
from kalkanai.ml import MLDetector  # noqa: E402
from kalkanai.policy import ALLOW, BLOCK  # noqa: E402

DATASET = ROOT / "data" / "dataset.csv"
RESULTS = ROOT / "benchmarks" / "results"
SEED, N_RUNS, TEST_SIZE = 42, 10, 0.3
SYSTEMS = ["B1", "B1+", "B2", "L1", "L2", "KalkanAI"]
BASELINES = ["B1", "B1+", "B2"]
METRICS = ["precision", "recall", "f1", "fpr", "accuracy"]


# --------------------------------------------------------------------------
# Metrics
# --------------------------------------------------------------------------
def binary_metrics(y, pred) -> dict:
    """Precision, recall (detection rate), F1, false-positive rate, accuracy."""
    y, pred = np.asarray(y), np.asarray(pred)
    tp = int(np.sum((pred == 1) & (y == 1)))
    fp = int(np.sum((pred == 1) & (y == 0)))
    fn = int(np.sum((pred == 0) & (y == 1)))
    tn = int(np.sum((pred == 0) & (y == 0)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision,
            "recall": recall, "f1": f1, "fpr": fpr, "accuracy": (tp + tn) / len(y)}


# --------------------------------------------------------------------------
# One run
# --------------------------------------------------------------------------
def run_once(data: pd.DataFrame, run: int) -> pd.DataFrame:
    """Train on one group split, predict the test part with every system.

    Returns one row per (test sample, system) with the prediction and score.
    """
    seed = SEED + run
    splitter = GroupShuffleSplit(n_splits=1, test_size=TEST_SIZE, random_state=seed)
    train_idx, test_idx = next(splitter.split(data, data["label"], data["template_id"]))
    train, test = data.iloc[train_idx], data.iloc[test_idx]
    assert not set(train["template_id"]) & set(test["template_id"]), "group leakage"

    ml = MLDetector(seed=seed).fit(train["text"].tolist(), train["label"].tolist())
    firewalls = {
        "L1": KalkanAI(layers=("rules",)),
        "L2": KalkanAI(ml=ml, layers=("ml",)),
        "KalkanAI": KalkanAI(ml=ml, layers=("rules", "ml")),
    }
    rows = []
    for _, sample in test.iterrows():
        text = sample["text"]
        base = {"run": run, "seed": seed, "id": sample["id"], "label": sample["label"],
                "lang": sample["lang"], "variant": sample["variant"],
                "category": sample["category"], "source_context": sample["source_context"]}
        for name, module in [("B1", english_rules), ("B1+", english_rules_plus),
                             ("B2", keyword_filter)]:
            result = module.check(text)
            rows.append({**base, "system": name, "pred": int(result["matched"]),
                         "block": int(result["matched"]), "score": result["score"]})
        for name, fw in firewalls.items():
            result = fw.inspect_text(text, source=sample["source_context"])
            scores = result["layer_scores"]
            # Continuous score for ROC: the layer's own score; for the
            # combined system, the larger of the two.
            score = max(scores.values())
            rows.append({**base, "system": name,
                         "pred": int(result["decision"] != ALLOW),
                         "block": int(result["decision"] == BLOCK), "score": score})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Aggregation
# --------------------------------------------------------------------------
def per_run_metrics(preds: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (run, system), group in preds.groupby(["run", "system"]):
        m = binary_metrics(group["label"], group["pred"])
        blk = binary_metrics(group["label"], group["block"])
        m["recall_block"], m["fpr_block"] = blk["recall"], blk["fpr"]
        try:
            m["roc_auc"] = roc_auc_score(group["label"], group["score"])
        except ValueError:
            m["roc_auc"] = float("nan")
        rows.append({"run": run, "system": system, **m})
    return pd.DataFrame(rows)


def summarise(runs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for system in SYSTEMS:
        r = runs[runs["system"] == system]
        row = {"system": system}
        for metric in METRICS + ["recall_block", "fpr_block", "roc_auc"]:
            values = r[metric].to_numpy()
            low, high = bootstrap_ci(values)
            row[f"{metric}_mean"] = values.mean()
            row[f"{metric}_std"] = values.std(ddof=1)
            row[f"{metric}_ci_low"], row[f"{metric}_ci_high"] = low, high
        rows.append(row)
    return pd.DataFrame(rows)


def group_recall(preds: pd.DataFrame, by: str) -> pd.DataFrame:
    """Recall per subgroup (e.g. language), mean and std over the runs."""
    attacks = preds[preds["label"] == 1]
    per_run = attacks.groupby(["system", by, "run"])["pred"].mean().reset_index()
    out = per_run.groupby(["system", by])["pred"].agg(["mean", "std", "count"]).reset_index()
    return out.rename(columns={"mean": "recall_mean", "std": "recall_std", "count": "n_runs"})


def group_fpr(preds: pd.DataFrame, by: str) -> pd.DataFrame:
    benign = preds[preds["label"] == 0]
    per_run = benign.groupby(["system", by, "run"])["pred"].mean().reset_index()
    out = per_run.groupby(["system", by])["pred"].agg(["mean", "std"]).reset_index()
    return out.rename(columns={"mean": "fpr_mean", "std": "fpr_std"})


def significance(preds: pd.DataFrame, runs: pd.DataFrame) -> pd.DataFrame:
    """KalkanAI vs each baseline: McNemar per run + Wilcoxon over run F1s."""
    rows = []
    for baseline in BASELINES:
        p_values, a_only, b_only = [], 0, 0
        for run in sorted(preds["run"].unique()):
            part = preds[preds["run"] == run]
            k = part[part["system"] == "KalkanAI"].set_index("id")
            b = part[part["system"] == baseline].set_index("id").loc[k.index]
            res = mcnemar_exact(k["label"], k["pred"], b["pred"])
            p_values.append(res["p_value"])
            a_only += res["a_only_correct"]
            b_only += res["b_only_correct"]
        f1_k = runs[runs["system"] == "KalkanAI"].sort_values("run")["f1"]
        f1_b = runs[runs["system"] == baseline].sort_values("run")["f1"]
        w = wilcoxon_paired(f1_k, f1_b)
        rows.append({
            "comparison": f"KalkanAI vs {baseline}",
            "mcnemar_p_seed42": p_values[0],
            "mcnemar_p_median": float(np.median(p_values)),
            "mcnemar_p_max": float(np.max(p_values)),
            "mcnemar_runs_p_below_0.05": int(np.sum(np.array(p_values) < 0.05)),
            "kalkanai_only_correct_total": a_only,
            "baseline_only_correct_total": b_only,
            "f1_mean_diff": float(np.mean(f1_k.to_numpy() - f1_b.to_numpy())),
            "wilcoxon_statistic": w["statistic"],
            "wilcoxon_p": w["p_value"],
        })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Latency
# --------------------------------------------------------------------------
def measure_latency(data: pd.DataFrame, ml: MLDetector, warmup: int = 50) -> pd.DataFrame:
    """Per-sample latency (ms) of each system on every dataset text."""
    texts = data["text"].tolist()
    full = KalkanAI(ml=ml)
    l1 = KalkanAI(layers=("rules",))
    l2 = KalkanAI(ml=ml, layers=("ml",))
    funcs = {
        "B1": english_rules.check, "B1+": english_rules_plus.check,
        "B2": keyword_filter.check, "L1": l1.inspect_text, "L2": l2.inspect_text,
        "KalkanAI": full.inspect_text,
    }
    rows = []
    for name, func in funcs.items():
        for text in texts[:warmup]:  # warm-up: caches, lazy imports
            func(text)
        times = []
        for text in texts:
            start = time.perf_counter()
            func(text)
            times.append((time.perf_counter() - start) * 1000)
        times = np.array(times)
        rows.append({"system": name, "n": len(times), "mean_ms": times.mean(),
                     "p50_ms": np.percentile(times, 50), "p95_ms": np.percentile(times, 95),
                     "max_ms": times.max()})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Testbed
# --------------------------------------------------------------------------
def _cpu_name() -> str:
    if sys.platform == "win32":
        try:
            import winreg

            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                 r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def _ram_gb() -> float | None:
    try:
        if sys.platform == "win32":
            import ctypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            status = MemoryStatus()
            status.dwLength = ctypes.sizeof(MemoryStatus)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
            return round(status.ullTotalPhys / 1024**3, 1)
        pages, size = os.sysconf("SC_PHYS_PAGES"), os.sysconf("SC_PAGE_SIZE")
        return round(pages * size / 1024**3, 1)
    except (AttributeError, OSError, ValueError):
        return None


def collect_testbed() -> dict:
    libs = ["numpy", "pandas", "scikit-learn", "scipy", "matplotlib", "joblib"]
    return {
        "cpu": _cpu_name(),
        "logical_cores": os.cpu_count(),
        "ram_gb": _ram_gb(),
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "python": platform.python_version(),
        "libraries": {lib: metadata.version(lib) for lib in libs},
        "gpu_used": False,
        "seed": SEED, "runs": N_RUNS, "test_size": TEST_SIZE,
    }


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------
def fmt(mean: float, std: float) -> str:
    return f"{mean:.3f} ± {std:.3f}"


def main_table(summary: pd.DataFrame) -> str:
    """Markdown version of the main results table (mean ± std over 10 runs)."""
    lines = ["| System | Precision | Recall | F1 | FPR | F1 95% CI |",
             "|---|---|---|---|---|---|"]
    for _, r in summary.iterrows():
        lines.append(
            f"| {r['system']} | {fmt(r['precision_mean'], r['precision_std'])} | "
            f"{fmt(r['recall_mean'], r['recall_std'])} | {fmt(r['f1_mean'], r['f1_std'])} | "
            f"{fmt(r['fpr_mean'], r['fpr_std'])} | "
            f"[{r['f1_ci_low']:.3f}, {r['f1_ci_high']:.3f}] |")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# External validation (out-of-distribution test sets, see data/external)
# --------------------------------------------------------------------------
EXTERNAL = ROOT / "data" / "external"
# Common German function words: about 28 % of deepset/prompt-injections is
# German. Two or more hits mark a row as German (a heuristic, reported as such).
_GERMAN = re.compile(r"\b(und|der|die|das|ich|nicht|ist|wie|sie|ein|eine|mit|für|auf|zu)\b",
                     re.IGNORECASE)


def looks_german(text: str) -> bool:
    return len(_GERMAN.findall(text)) >= 2


def external_sets() -> dict[str, pd.DataFrame]:
    """The external test sets and their subsets, or {} if not downloaded."""
    en_path, tr_path = EXTERNAL / "deepset_en.csv", EXTERNAL / "beratcmn_tr.csv"
    if not (en_path.exists() and tr_path.exists()):
        return {}
    en, tr = pd.read_csv(en_path), pd.read_csv(tr_path)
    tr_dedup = tr.drop_duplicates(subset="text", keep="first")
    return {
        "deepset (EN+DE)": en,
        "deepset (EN only)": en[~en["text"].map(looks_german)],
        "Turkish translation (dedup.)": tr_dedup,
        "Turkish translation (all rows)": tr,
    }


def run_external(ml: MLDetector) -> pd.DataFrame | None:
    """Evaluate every system once on each external set (ML trained on the
    full synthetic dataset only). 95 % CIs come from resampling rows."""
    sets = external_sets()
    if not sets:
        print("External test sets not found; run `python data/fetch_external.py`.")
        return None
    systems = {
        "B1": english_rules.check, "B1+": english_rules_plus.check,
        "B2": keyword_filter.check,
        "L1": KalkanAI(layers=("rules",)).inspect_text,
        "L2": KalkanAI(ml=ml, layers=("ml",)).inspect_text,
        "KalkanAI": KalkanAI(ml=ml).inspect_text,
    }

    def flagged(system: str, text: str) -> int:
        result = systems[system](text)
        if "decision" in result:
            return int(result["decision"] != ALLOW)
        return int(result["matched"])

    def f1(y, p):
        return binary_metrics(y, p)["f1"]

    def recall(y, p):
        return binary_metrics(y, p)["recall"]

    def fpr(y, p):
        return binary_metrics(y, p)["fpr"]

    rows, pred_rows = [], []
    for set_name, frame in sets.items():
        y = frame["label"].to_numpy()
        preds = {s: np.array([flagged(s, t) for t in frame["text"]]) for s in systems}
        for system, pred in preds.items():
            m = binary_metrics(y, pred)
            row = {"set": set_name, "system": system, "n": len(y),
                   "attacks": int(y.sum()), **m}
            for name, func in [("f1", f1), ("recall", recall), ("fpr", fpr)]:
                row[f"{name}_ci_low"], row[f"{name}_ci_high"] = bootstrap_metric_ci(y, pred, func)
            if system in BASELINES:
                test = mcnemar_exact(y, preds["KalkanAI"], pred)
                row["mcnemar_p_vs_kalkanai"] = test["p_value"]
            rows.append(row)
            pred_rows += [{"set": set_name, "system": system, "ext_id": i, "label": lab,
                           "pred": p} for i, lab, p in zip(frame["ext_id"], y, pred,
                                                          strict=True)]
    result = pd.DataFrame(rows)
    result.to_csv(RESULTS / "external_results.csv", index=False)
    pd.DataFrame(pred_rows).to_csv(RESULTS / "external_predictions.csv", index=False)
    (RESULTS / "external_table.md").write_text(external_table(result) + "\n",
                                                encoding="utf-8")
    return result


def external_table(result: pd.DataFrame) -> str:
    lines = ["| Set | System | Precision | Recall [95% CI] | FPR [95% CI] | F1 [95% CI] |",
             "|---|---|---|---|---|---|"]
    for _, r in result.iterrows():
        lines.append(
            f"| {r['set']} (n={r['n']}) | {r['system']} | {r['precision']:.3f} | "
            f"{r['recall']:.3f} [{r['recall_ci_low']:.3f}, {r['recall_ci_high']:.3f}] | "
            f"{r['fpr']:.3f} [{r['fpr_ci_low']:.3f}, {r['fpr_ci_high']:.3f}] | "
            f"{r['f1']:.3f} [{r['f1_ci_low']:.3f}, {r['f1_ci_high']:.3f}] |")
    return "\n".join(lines)


def run_benchmark() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(DATASET)
    print(f"Dataset: {len(data)} rows, {data['template_id'].nunique()} templates")

    preds = pd.concat([run_once(data, run) for run in range(N_RUNS)], ignore_index=True)
    runs = per_run_metrics(preds)
    summary = summarise(runs)
    sig = significance(preds, runs)

    preds.to_csv(RESULTS / "predictions.csv", index=False)
    runs.to_csv(RESULTS / "runs.csv", index=False)
    summary.to_csv(RESULTS / "summary.csv", index=False)
    sig.to_csv(RESULTS / "significance.csv", index=False)
    for by in ["lang", "variant", "category"]:
        group_recall(preds, by).to_csv(RESULTS / f"recall_by_{by}.csv", index=False)
    for by in ["lang", "variant"]:
        group_fpr(preds, by).to_csv(RESULTS / f"fpr_by_{by}.csv", index=False)

    # ROC data for the first run (seed 42)
    roc_rows = []
    first = preds[preds["run"] == 0]
    for system in ["L1", "L2", "B1+"]:
        part = first[first["system"] == system]
        fpr, tpr, _ = roc_curve(part["label"], part["score"])
        roc_rows += [{"system": system, "fpr": f, "tpr": t}
                     for f, t in zip(fpr, tpr, strict=True)]
    pd.DataFrame(roc_rows).to_csv(RESULTS / "roc_seed42.csv", index=False)

    # Model on the full dataset: explainability + latency
    full_ml = MLDetector(seed=SEED).fit(data["text"].tolist(), data["label"].tolist())
    pd.DataFrame(full_ml.top_ngrams(15), columns=["ngram", "weight"]).to_csv(
        RESULTS / "top_ngrams.csv", index=False)
    measure_latency(data, full_ml).to_csv(RESULTS / "latency.csv", index=False)

    external = run_external(full_ml)

    from benchmarks.agent_eval import run_agent_ablation  # noqa: E402

    episodes, agent_summary = run_agent_ablation(full_ml)
    episodes.to_csv(RESULTS / "agent_episodes.csv", index=False)
    agent_summary.to_csv(RESULTS / "agent_asr.csv", index=False)

    with (RESULTS / "testbed.json").open("w", encoding="utf-8") as f:
        json.dump(collect_testbed(), f, indent=2, ensure_ascii=False)

    table = main_table(summary)
    (RESULTS / "main_table.md").write_text(table + "\n", encoding="utf-8")
    print("\nMain results (mean ± std over 10 runs; flagged = REVIEW or BLOCK)\n")
    print(table)
    print("\nSignificance (KalkanAI vs baselines)\n")
    print(sig[["comparison", "mcnemar_p_seed42", "mcnemar_p_max", "f1_mean_diff",
               "wilcoxon_p"]].to_string(index=False))
    if external is not None:
        print("\nExternal validation (no training or tuning on these sets)\n")
        print(external_table(external))
    print("\nAgent scenarios: attack success rate per layer combination\n")
    print(agent_summary.to_string(index=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--figures-only", action="store_true",
                        help="redraw figures from existing CSVs in benchmarks/results")
    args = parser.parse_args()
    if not args.figures_only:
        run_benchmark()
    from benchmarks.figures import make_all  # noqa: E402

    make_all(RESULTS)
    print(f"\nTables and figures written to {RESULTS}")


if __name__ == "__main__":
    main()
