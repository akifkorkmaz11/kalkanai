"""Tests for the benchmark statistics helpers."""

import pytest

from benchmarks.stats import bootstrap_ci, mcnemar_exact, wilcoxon_paired


def test_mcnemar_identical_predictions():
    result = mcnemar_exact([1, 0, 1, 0], [1, 0, 0, 0], [1, 0, 0, 0])
    assert result == {"a_only_correct": 0, "b_only_correct": 0, "p_value": 1.0}


def test_mcnemar_clear_difference():
    y = [1] * 20
    a = [1] * 20          # A always right
    b = [0] * 20          # B always wrong
    result = mcnemar_exact(y, a, b)
    assert result["a_only_correct"] == 20
    assert result["p_value"] < 0.001


def test_wilcoxon_consistent_improvement():
    x = [0.9, 0.91, 0.92, 0.88, 0.9, 0.93, 0.89, 0.9, 0.91, 0.92]
    y = [v - 0.2 - 0.01 * i for i, v in enumerate(x)]
    assert wilcoxon_paired(x, y)["p_value"] == pytest.approx(0.001953, abs=1e-5)


def test_wilcoxon_identical():
    assert wilcoxon_paired([0.5] * 10, [0.5] * 10)["p_value"] == 1.0


def test_bootstrap_metric_ci_contains_point_estimate():
    from benchmarks.stats import bootstrap_metric_ci

    y = [1, 1, 1, 1, 0, 0, 0, 0] * 10
    p = [1, 1, 1, 0, 0, 0, 0, 1] * 10

    def accuracy(a, b):
        return float((a == b).mean())

    low, high = bootstrap_metric_ci(y, p, accuracy)
    assert low <= 0.75 <= high


def test_bootstrap_ci_contains_mean():
    values = [0.8, 0.82, 0.79, 0.81, 0.85, 0.8, 0.78, 0.83, 0.82, 0.8]
    low, high = bootstrap_ci(values)
    assert low <= sum(values) / len(values) <= high
