import numpy as np
import pytest

import stats


def test_holm_matches_statsmodels():
    from statsmodels.stats.multitest import multipletests
    p = [0.01, 0.04, 0.03, 0.005]
    assert np.allclose(stats.holm(p), multipletests(p, method="holm")[1])


def test_mcnemar_matches_binomial():
    from scipy.stats import binomtest
    a = [1, 1, 0, 0, 1, 0, 1, 1, 0, 1]
    b = [0, 1, 1, 0, 0, 0, 0, 1, 0, 0]
    assert stats.mcnemar_exact(a, b) == pytest.approx(binomtest(1, 5, 0.5).pvalue)


def test_tost_and_classes():
    assert stats.tost_from_ci(0.9, 1.1, 0.85, 1 / 0.85)
    assert not stats.tost_from_ci(0.8, 1.1, 0.85, 1 / 0.85)
    assert stats.classify_ratio(0.6, 0.8, 0.85) == "gain"
    assert stats.classify_ratio(0.9, 1.1, 0.85) == "equivalent"
    assert stats.classify_ratio(0.7, 1.0, 0.85) == "inconclusive"
    assert stats.classify_ratio(1.2, 1.5, 0.85) == "worse"


def test_bootstrap_centres_on_mean():
    a = [1] * 30 + [0] * 10
    b = [0] * 20 + [1] * 10 + [0] * 10
    mean, lo, hi, _ = stats.paired_bootstrap_diff(a, b, ["x"] * 40, 500, 1)
    assert mean == pytest.approx(0.5)
    assert lo < mean < hi


def test_krippendorff_against_reference():
    kd = pytest.importorskip("krippendorff")
    rng = np.random.default_rng(3)
    units = {f"u{i}": list(rng.integers(0, 2, size=2).astype(float)) for i in range(60)}
    units["u0"] = [1.0, 1.0, 0.0]
    raters = 3
    mat = np.full((raters, len(units)), np.nan)
    for j, v in enumerate(units.values()):
        mat[: len(v), j] = v
    ref = kd.alpha(reliability_data=mat, level_of_measurement="nominal")
    assert stats.krippendorff_alpha(units, "nominal") == pytest.approx(ref, abs=1e-9)


def test_krippendorff_perfect_agreement():
    assert stats.krippendorff_alpha({"a": [1, 1], "b": [0, 0], "c": [1, 1]}) == pytest.approx(1.0)
