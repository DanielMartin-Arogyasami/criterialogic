"""Multi-predictor logistic regression, TOST equivalence and exact McNemar."""
import math
import random

import pytest

from criterialogic.metrics.regression import fit_logistic, mcnemar_exact, tost_equivalence


def _simulate(n, seed=1):
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n):
        x1, x2 = rng.gauss(0, 1), float(rng.random() < 0.5)
        p = 1 / (1 + math.exp(-(0.5 + 1.0 * x1 - 0.7 * x2)))
        X.append([1.0, x1, x2])
        y.append(rng.random() < p)
    return X, y


def test_recovers_known_coefficients():
    X, y = _simulate(4000)
    fit = fit_logistic(X, y, ["intercept", "x1", "x2"])
    c = fit["coefficients"]
    assert abs(c["intercept"]["beta"] - 0.5) < 0.15
    assert abs(c["x1"]["beta"] - 1.0) < 0.15
    assert abs(c["x2"]["beta"] + 0.7) < 0.15
    assert c["x1"]["ci95"][0] < 1.0 < c["x1"]["ci95"][1]


def test_cluster_robust_errors_do_not_count_copies_as_new_evidence():
    X, y = _simulate(1500, seed=4)
    single = fit_logistic(X, y, ["i", "x1", "x2"])["coefficients"]["x1"]["se"]
    doubled = fit_logistic(X + X, y + y, ["i", "x1", "x2"])["coefficients"]["x1"]["se"]
    clustered = fit_logistic(X + X, y + y, ["i", "x1", "x2"],
                             clusters=[str(i) for i in range(len(X))] * 2)["coefficients"]["x1"]["se"]
    assert doubled < 0.8 * single           # naive errors shrink with copied rows
    assert abs(clustered - single) / single < 0.1  # clustered errors do not


def test_separation_and_constant_outcomes_are_reported_not_estimated():
    X = [[1.0, float(i % 2)] for i in range(40)]
    assert fit_logistic(X, [i % 2 == 1 for i in range(40)], ["i", "x"])["estimable"] is False
    assert fit_logistic(X, [True] * 40, ["i", "x"])["reason"] == "outcome is constant"
    with pytest.raises(ValueError):
        fit_logistic([[1.0]], [True, False], ["i"])


def test_tost_equivalence():
    assert tost_equivalence(0.0, 0.05, 0.16)["equivalent"] is True
    assert tost_equivalence(0.2, 0.05, 0.16)["equivalent"] is False
    r = tost_equivalence(0.0, 0.05, 0.16)
    assert abs(r["ci"][0] + 1.6449 * 0.05) < 1e-3 and r["ci_level"] == pytest.approx(0.9)


def test_exact_mcnemar():
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(10, 0) == pytest.approx(2 / 1024)
    assert mcnemar_exact(3, 7) == mcnemar_exact(7, 3)
    assert mcnemar_exact(5, 5) == 1.0
