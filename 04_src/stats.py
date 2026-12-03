"""Statistics for the null plan: bootstrap on the replicate unit, paired tests, equivalence (TOST) and Holm.
Each function is tested against a reference value in tests/test_stats.py.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats as st


def holm(pvals: list[float]) -> list[float]:
    """Holm (1979) step-down adjusted p-values, in the original order."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj, running = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def mcnemar_exact(a: list[int], b: list[int]) -> float:
    """Two-sided exact McNemar p-value for paired binary outcomes."""
    n01 = sum(1 for x, y in zip(a, b) if x == 0 and y == 1)
    n10 = sum(1 for x, y in zip(a, b) if x == 1 and y == 0)
    n = n01 + n10
    if n == 0:
        return 1.0
    return float(st.binomtest(n01, n, 0.5).pvalue)


def paired_bootstrap_diff(a: list[int], b: list[int], strata: list[str], reps: int, seed: int, ci: float = 0.95):
    """Mean of (a - b) with a percentile interval, resampling items within strata (error category)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a - b
    rng = np.random.default_rng(seed)
    groups = {}
    for i, s in enumerate(strata):
        groups.setdefault(s, []).append(i)
    boots = np.empty(reps)
    for r in range(reps):
        idx = np.concatenate([rng.choice(g, size=len(g), replace=True) for g in groups.values()])
        boots[r] = d[idx].mean()
    lo, hi = np.quantile(boots, [(1 - ci) / 2, 1 - (1 - ci) / 2])
    return float(d.mean()), float(lo), float(hi), boots


def tost_from_ci(lo90: float, hi90: float, low_bound: float, high_bound: float) -> bool:
    """Equivalence holds when the 90% interval lies inside the bounds (Schuirmann, 1987; Lakens, 2017)."""
    return low_bound < lo90 and hi90 < high_bound


def classify_ratio(lo90: float, hi90: float, margin: float) -> str:
    """Pre-committed outcome classes for a time ratio (main / comparator)."""
    upper = 1 / margin
    if hi90 < margin:
        return "gain"
    if lo90 > upper:
        return "worse"
    if margin < lo90 and hi90 < upper:
        return "equivalent"
    return "inconclusive"


def boot_p_two_sided(boots: np.ndarray, null: float = 0.0) -> float:
    """Two-sided bootstrap p-value for a statistic against a null value."""
    b = np.asarray(boots)
    p = 2 * min((b <= null).mean(), (b >= null).mean())
    return float(min(1.0, max(p, 1.0 / (len(b) + 1))))


def geometric_mean_ratio_ci(x: list[float], y: list[float]) -> tuple[float, float, float]:
    """Welch interval on log scale for a ratio of geometric means (used in tests only)."""
    lx, ly = np.log(x), np.log(y)
    d = lx.mean() - ly.mean()
    se = math.sqrt(lx.var(ddof=1) / len(lx) + ly.var(ddof=1) / len(ly))
    return math.exp(d), math.exp(d - 1.96 * se), math.exp(d + 1.96 * se)


def krippendorff_alpha(units: dict[str, list[float]], level: str = "nominal") -> float:
    """Krippendorff's alpha for units rated by two or more raters (missing ratings allowed).
    units: unit id -> list of the ratings it received. level: 'nominal' or 'interval'."""
    def delta(a, b):
        return float(a != b) if level == "nominal" else (a - b) ** 2
    pairable = {u: v for u, v in units.items() if len(v) >= 2}
    values = [x for v in pairable.values() for x in v]
    n = len(values)
    if n < 2:
        return float("nan")
    do = 0.0
    for v in pairable.values():
        m = len(v)
        do += sum(delta(v[i], v[j]) for i in range(m) for j in range(m) if i != j) / (m - 1)
    do /= n
    de = sum(delta(a, b) for i, a in enumerate(values) for j, b in enumerate(values) if i != j) / (n * (n - 1))
    return 1.0 if de == 0 else 1.0 - do / de
