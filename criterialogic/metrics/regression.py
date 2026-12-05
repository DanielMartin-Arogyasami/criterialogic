"""Multi-predictor logistic regression, an equivalence test, and McNemar's exact test.

``stats.item_level_trend`` fits one predictor at a time. The v3 analysis needs several
at once: depth and size together, their interaction, the (root operator, label) cell
that the released sets left unbalanced, and one term per model when models are pooled.
It also needs standard errors that respect clustering, because the same item is
answered by several models and, with replicates, several times by one model.

Standard library only, like the rest of ``metrics``: Newton-Raphson on the
log-likelihood with a Gauss-Jordan solve, which is quick for the dozen or so
parameters these models have.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

Z95 = 1.959963984540054
Z90 = 1.6448536269514722


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _sigmoid(t: float) -> float:
    if t >= 0:
        return 1.0 / (1.0 + math.exp(-t))
    e = math.exp(t)
    return e / (1.0 + e)


def _invert(a: list[list[float]]) -> list[list[float]]:
    """Gauss-Jordan inverse with partial pivoting. Raises on a singular matrix."""
    n = len(a)
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            raise ValueError("singular matrix: a predictor is constant or a linear combination of others")
        m[col], m[piv] = m[piv], m[col]
        p = m[col][col]
        m[col] = [v / p for v in m[col]]
        for r in range(n):
            if r != col and m[r][col] != 0.0:
                f = m[r][col]
                m[r] = [vr - f * vc for vr, vc in zip(m[r], m[col])]
    return [row[n:] for row in m]


def _matvec(a: list[list[float]], v: list[float]) -> list[float]:
    return [sum(x * y for x, y in zip(row, v)) for row in a]


def fit_logistic(
    X: Sequence[Sequence[float]],
    y: Sequence[int | bool],
    names: Sequence[str],
    clusters: Sequence[str] | None = None,
    ridge: float = 0.0,
    max_iter: int = 100,
    tol: float = 1e-9,
) -> dict:
    """Maximum-likelihood logistic regression of ``y`` on the columns of ``X``.

    ``X`` must include an intercept column if one is wanted. With ``clusters``, the
    reported standard errors are cluster-robust (sandwich, with the usual G/(G-1) and
    (N-1)/(N-K) small-sample factors); otherwise they come from the inverse Hessian.
    ``ridge`` adds a small L2 penalty, off by default.

    A fit whose coefficients run off to infinity (complete or quasi-complete
    separation, e.g. a model that is always right in some cell) is reported with
    ``estimable=False`` instead of with meaningless standard errors.
    """
    n, k = len(X), len(names)
    if n == 0 or any(len(row) != k for row in X):
        raise ValueError("X must be non-empty with one value per name in every row")
    yy = [1.0 if v else 0.0 for v in y]
    if len(yy) != n:
        raise ValueError("X and y differ in length")
    out: dict = {"n": n, "names": list(names), "estimable": True}
    if all(v == yy[0] for v in yy):
        out.update(estimable=False, reason="outcome is constant")
        return out

    beta = [0.0] * k
    converged = False
    for _ in range(max_iter):
        grad = [0.0] * k
        hess = [[0.0] * k for _ in range(k)]
        for row, yi in zip(X, yy):
            p = _sigmoid(sum(b * x for b, x in zip(beta, row)))
            w = p * (1.0 - p)
            r = yi - p
            for a in range(k):
                grad[a] += row[a] * r
                wa = w * row[a]
                if wa:
                    ha = hess[a]
                    for b in range(a, k):
                        ha[b] += wa * row[b]
        for a in range(k):
            grad[a] -= ridge * beta[a]
            hess[a][a] += ridge
            for b in range(a):
                hess[a][b] = hess[b][a]
        try:
            step = _matvec(_invert(hess), grad)
        except ValueError as e:
            out.update(estimable=False, reason=str(e))
            return out
        beta = [b + s for b, s in zip(beta, step)]
        if max(abs(s) for s in step) < tol:
            converged = True
            break
    if not converged or max(abs(b) for b in beta) > 15:
        out.update(estimable=False, reason="no finite maximum (separation): some cell is all right or all wrong")
        return out

    info = [[0.0] * k for _ in range(k)]
    loglik = 0.0
    probs = []
    for row, yi in zip(X, yy):
        p = _sigmoid(sum(b * x for b, x in zip(beta, row)))
        probs.append(p)
        loglik += yi * math.log(max(p, 1e-300)) + (1 - yi) * math.log(max(1 - p, 1e-300))
        w = p * (1 - p)
        for a in range(k):
            for b in range(k):
                info[a][b] += w * row[a] * row[b]
    for a in range(k):
        info[a][a] += ridge
    bread = _invert(info)
    if clusters is not None:
        if len(clusters) != n:
            raise ValueError("clusters and X differ in length")
        scores: dict[str, list[float]] = {}
        for row, yi, p, c in zip(X, yy, probs, clusters):
            s = scores.setdefault(c, [0.0] * k)
            for a in range(k):
                s[a] += row[a] * (yi - p)
        meat = [[0.0] * k for _ in range(k)]
        for s in scores.values():
            for a in range(k):
                for b in range(k):
                    meat[a][b] += s[a] * s[b]
        g = len(scores)
        factor = (g / (g - 1)) * ((n - 1) / (n - k)) if g > 1 and n > k else 1.0
        tmp = [[sum(bread[a][m] * meat[m][b] for m in range(k)) for b in range(k)] for a in range(k)]
        cov = [[factor * sum(tmp[a][m] * bread[m][b] for m in range(k)) for b in range(k)] for a in range(k)]
        out["se_type"] = f"cluster-robust ({g} clusters)"
    else:
        cov = bread
        out["se_type"] = "model-based"
    coefs = {}
    for a, name in enumerate(names):
        se = math.sqrt(max(cov[a][a], 0.0))
        b = beta[a]
        coefs[name] = {
            "beta": b, "se": se,
            "ci95": (b - Z95 * se, b + Z95 * se),
            "odds_ratio": math.exp(b),
            "or_ci95": (math.exp(b - Z95 * se), math.exp(b + Z95 * se)),
            "p": 2 * (1 - _norm_cdf(abs(b / se))) if se > 0 else float("nan"),
        }
    out.update(coefficients=coefs, loglik=loglik, converged=True)
    return out


def tost_equivalence(beta: float, se: float, margin: float, alpha: float = 0.05) -> dict:
    """Two one-sided tests: is the coefficient inside (-margin, +margin)?

    Equivalence is declared when both one-sided p-values are below ``alpha``, which is
    the same as the (1 - 2*alpha) confidence interval lying inside the margin. Use it to
    say "no depth effect larger than the margin", which a non-significant test cannot.
    The margin must be fixed before the data are seen.
    """
    if margin <= 0 or se <= 0:
        raise ValueError("margin and se must be positive")
    p_lower = 1 - _norm_cdf((beta + margin) / se)  # H0: beta <= -margin
    p_upper = _norm_cdf((beta - margin) / se)       # H0: beta >= +margin
    z = -_inv_norm(alpha)
    ci = (beta - z * se, beta + z * se)
    p = max(p_lower, p_upper)
    return {"margin": margin, "p_lower": p_lower, "p_upper": p_upper, "p_tost": p,
            "ci": ci, "ci_level": 1 - 2 * alpha, "equivalent": p < alpha}


def _inv_norm(p: float) -> float:
    """Inverse standard normal CDF by bisection; plenty for confidence levels."""
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value for paired binary outcomes.

    ``b`` and ``c`` are the discordant counts (right on one version and wrong on the
    other, in each direction). Under the null each discordant pair goes either way with
    probability one half.
    """
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)
