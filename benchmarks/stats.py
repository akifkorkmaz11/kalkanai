"""Statistical tests used by the benchmark.

* McNemar's exact test: are two classifiers wrong on *different* test samples
  more often than chance? It compares paired predictions on the same test set.
* Wilcoxon signed-rank test: over the 10 runs, is one system's F1 consistently
  higher than another's? Non-parametric: no normality assumption for 10 values.
* Bootstrap 95% confidence interval of the mean of the per-run values.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import binomtest, wilcoxon

SEED = 42


def mcnemar_exact(y_true, pred_a, pred_b) -> dict:
    """Exact (binomial) McNemar test on paired 0/1 predictions.

    b = samples A gets right and B gets wrong; c = the opposite.
    Under H0 (equal error rates) b ~ Binomial(b + c, 0.5).
    """
    y, a, b_ = (np.asarray(v, dtype=int) for v in (y_true, pred_a, pred_b))
    a_right, b_right = a == y, b_ == y
    b = int(np.sum(a_right & ~b_right))
    c = int(np.sum(~a_right & b_right))
    p = 1.0 if b + c == 0 else float(binomtest(b, b + c, 0.5).pvalue)
    return {"a_only_correct": b, "b_only_correct": c, "p_value": p}


def wilcoxon_paired(x, y) -> dict:
    """Two-sided Wilcoxon signed-rank test on paired per-run scores."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if np.allclose(x, y):
        return {"statistic": 0.0, "p_value": 1.0}
    res = wilcoxon(x, y, alternative="two-sided", zero_method="wilcox")
    return {"statistic": float(res.statistic), "p_value": float(res.pvalue)}


def bootstrap_metric_ci(y_true, pred, metric, n_boot: int = 2000, alpha: float = 0.05,
                        seed: int = SEED) -> tuple[float, float]:
    """Percentile bootstrap CI of metric(y, pred), resampling test samples.

    Used for the external test sets, which are evaluated once (no repeated
    splits), so the uncertainty comes from the finite sample of rows.
    """
    y, p = np.asarray(y_true), np.asarray(pred)
    rng = np.random.default_rng(seed)
    stats = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        stats.append(metric(y[idx], p[idx]))
    return float(np.quantile(stats, alpha / 2)), float(np.quantile(stats, 1 - alpha / 2))


def bootstrap_ci(values, n_boot: int = 10_000, alpha: float = 0.05,
                 seed: int = SEED) -> tuple[float, float]:
    """Percentile bootstrap CI for the mean of `values`."""
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(values, size=(n_boot, len(values)), replace=True).mean(axis=1)
    return float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))
