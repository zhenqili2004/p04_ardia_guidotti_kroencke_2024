"""
Tests for `extension.diagnostics`: rho_hat, its standard error, spread_x1,
the over-identification z, and edge_diagnostics.

1. Hand-computed cases: Newey-West on the six-number series of the
   handoff's Appendix A, and rho_hat / its delta-method SE on short series
   small enough to do on paper.
2. Edge cases: a non-positive mean(x1) (which the first rows of the
   reference fixture produce) gives rho_hat = NaN with a warning and
   spread_x1 = 0, not a huge number.
3. Statistical checks on the existing simulator, where the paper's
   assumptions hold (rho = 0): rho_hat is near zero, and its reported
   standard error matches the spread of rho_hat across independent seeds.
   Tests with rho > 0 need the violation simulator and are added with the
   experiments.
4. edge_diagnostics returns the same numbers as the individual functions.
"""

import doctest
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from estimators import edge, edge_moments
from extension import (
    edge_diagnostics,
    newey_west_se,
    overid_z,
    rho_hat,
    spread_x1,
)
from extension.diagnostics import (
    RELIABLE_MAX_RHO_SE,
    RELIABLE_MIN_BARS,
    RELIABLE_MIN_MOMENTS,
    _overid_z_from_moments,
    _rho_hat_from_moments,
    _rho_hat_se_from_moments,
)
from simulations.simulator import simulate_ohlc

FIXTURES = Path(__file__).parent.parent / "estimators" / "_fixtures"
df = pd.read_csv(FIXTURES / "ohlc.csv")

# Appendix A of the handoff: d = (0.6, 0.5, 0.1, -0.2, 0.3, 0.2), N = 6.
#   mean = 0.25; deviations (0.35, 0.25, -0.15, -0.45, 0.05, -0.05)
#   gamma_0 = 0.415 / 6,  gamma_1 = 0.0925 / 6
#   SE_NW  = sqrt((gamma_0 + gamma_1) / 6) = 0.118732
#   SE_iid = sqrt(gamma_0 / 6)             = 0.107367
#   z = 0.25 / 0.118732                    = 2.10559
APPENDIX_A = [0.6, 0.5, 0.1, -0.2, 0.3, 0.2]


# ===========================================================================
# 1. Hand-computed cases
# ===========================================================================


@pytest.mark.parametrize("lags, expected", [(1, 0.118732), (0, 0.107367)])
def test_newey_west_se_appendix_a(lags, expected):
    assert newey_west_se(APPENDIX_A, lags=lags) == pytest.approx(expected, abs=5e-7)


def test_newey_west_se_ignores_leading_and_trailing_nan():
    """Moment series start with NaN (no previous bar); that must not matter."""
    padded = [np.nan, *APPENDIX_A, np.nan]
    assert newey_west_se(padded) == pytest.approx(newey_west_se(APPENDIX_A), rel=1e-12)


def test_overid_z_appendix_a():
    # With x2 = 0, d = x1 - x2 is the Appendix A series itself.
    z = _overid_z_from_moments(APPENDIX_A, np.zeros(6), lags=1)
    assert z == pytest.approx(2.10559, abs=5e-5)


def test_rho_hat_exact_on_constant_moments():
    # mean(x1) = 2, mean(x2) = 1  ->  rho_hat = 1 - 1/2 = 0.5
    assert _rho_hat_from_moments([2.0, 2.0, 2.0], [1.0, 1.0, 1.0]) == 0.5


def test_rho_hat_delta_method_se_by_hand():
    # x1 = (2, 4, 2, 4), x2 = (1, 1, 2, 2): mean(x1) = 3, mean(x2) = 1.5,
    # rho_hat = 0.5. d = x1 - x2 = (1, 3, 0, 2); influence u = d - 0.5 x1
    # = (0, 1, -1, 0), mean 0. gamma_0 = 2/4, gamma_1 = (0 - 1 + 0)/4,
    # SE_NW(u) = sqrt((0.5 - 0.25) / 4) = 0.25, SE(rho_hat) = 0.25 / 3.
    x1, x2 = [2.0, 4.0, 2.0, 4.0], [1.0, 1.0, 2.0, 2.0]
    rho = _rho_hat_from_moments(x1, x2)
    assert rho == pytest.approx(0.5)
    assert _rho_hat_se_from_moments(x1, x2, rho, lags=1) == pytest.approx(0.25 / 3)


# ===========================================================================
# 2. Non-positive mean(x1)
# ===========================================================================


def test_nonpositive_mean_x1_gives_nan_and_warning():
    with pytest.warns(RuntimeWarning, match="not positive"):
        assert np.isnan(_rho_hat_from_moments([-1.0, 0.5], [0.2, 0.1]))


def test_short_fixture_sample_with_negative_mean_x1():
    """The first 20 fixture rows have mean(x1) < 0: a real short-sample case."""
    short = df.iloc[:20]
    assert (
        np.nanmean(edge_moments(short.Open, short.High, short.Low, short.Close).x1) < 0
    )
    with pytest.warns(RuntimeWarning, match="not positive"):
        assert np.isnan(rho_hat(short.Open, short.High, short.Low, short.Close))
    assert spread_x1(short.Open, short.High, short.Low, short.Close) == 0.0
    with pytest.warns(RuntimeWarning):
        d = edge_diagnostics(short.Open, short.High, short.Low, short.Close)
    assert np.isnan(d.rho_hat_se) and not d.reliable
    # A negative squared spread is reported as zero (the paper's Eq. 26),
    # whereas edge() would return sqrt(|s2|) > 0.
    assert d.s2 < 0 and d.spread == 0.0
    assert edge(short.Open, short.High, short.Low, short.Close) > 0


# ===========================================================================
# 3. Statistical checks where the paper's assumptions hold (rho = 0)
# ===========================================================================
# Spread 2% and per-bar volatility 1% (S / sigma = 2), 5,000 bars of 100
# trades: deep inside the applicable region, so rho_hat should be precise.
# Calibration run while writing these tests (40 seeds): sd(rho_hat) = 0.019,
# mean reported SE = 0.018.

SIM_KW = {"n": 5000, "trades": 100, "spread": 0.02, "volatility": 0.01}


def test_rho_hat_near_zero_without_order_splitting():
    bars = simulate_ohlc(**SIM_KW, rng=np.random.default_rng(2024))
    d = edge_diagnostics(bars.Open, bars.High, bars.Low, bars.Close)
    # 4 reported standard errors: a false failure has probability ~6e-5.
    assert abs(d.rho_hat) < 4 * d.rho_hat_se, (
        f"rho_hat={d.rho_hat:.4f}, se={d.rho_hat_se:.4f}"
    )
    assert abs(d.z_overid) < 4
    assert d.reliable
    # Both spread estimates recover the true 2% spread (EDGE's own MC error
    # at this size is well under 5%).
    assert d.spread == pytest.approx(0.02, rel=0.05)
    assert d.spread_x1 == pytest.approx(0.02, rel=0.05)


def test_rho_hat_se_matches_spread_across_seeds():
    """The delta-method Newey-West SE is the right size.

    Across 40 independent series, the standard deviation of rho_hat should
    match the average reported SE. With 40 draws the sample SD has about
    11% relative error, so [0.7, 1.4] leaves roughly three of those on each
    side. A wrong scaling (e.g. dividing by mean(x1)**2) fails by orders of
    magnitude.
    """
    estimates, ses = [], []
    for seed in range(40):
        bars = simulate_ohlc(**SIM_KW, rng=np.random.default_rng(seed))
        d = edge_diagnostics(bars.Open, bars.High, bars.Low, bars.Close)
        estimates.append(d.rho_hat)
        ses.append(d.rho_hat_se)
    ratio = np.std(estimates, ddof=1) / np.mean(ses)
    assert 0.7 <= ratio <= 1.4, f"sd(rho_hat) / mean(SE) = {ratio:.3f}"


# ===========================================================================
# 4. edge_diagnostics agrees with the individual functions
# ===========================================================================


def test_edge_diagnostics_matches_individual_functions():
    o, h, lo, c = df.Open, df.High, df.Low, df.Close
    d = edge_diagnostics(o, h, lo, c)
    # The fixture's estimate is positive, so the paper's zero floor and
    # edge()'s sqrt(|s2|) agree here; the short-sample test covers s2 < 0.
    assert d.spread == pytest.approx(edge(o, h, lo, c), rel=1e-12)
    assert d.s2 == pytest.approx(edge_moments(o, h, lo, c).s2, rel=1e-12)
    assert d.spread_x1 == pytest.approx(spread_x1(o, h, lo, c), rel=1e-12)
    assert d.rho_hat == pytest.approx(rho_hat(o, h, lo, c), rel=1e-12)
    assert d.z_overid == pytest.approx(overid_z(o, h, lo, c), rel=1e-12)
    assert d.w2 == pytest.approx(edge_moments(o, h, lo, c).w2, rel=1e-12)
    half_width = 1.959964 * d.rho_hat_se
    assert d.rho_hat_ci == pytest.approx(
        (d.rho_hat - half_width, d.rho_hat + half_width)
    )
    assert d.n_bars == len(df)


def test_reliable_requires_enough_bars():
    few = df.iloc[: RELIABLE_MIN_BARS - 1]
    d = edge_diagnostics(few.Open, few.High, few.Low, few.Close)
    assert d.n_bars < RELIABLE_MIN_BARS and not d.reliable


def _precise_bars(n: int) -> np.ndarray:
    """Complete bars whose rho_hat SE (about 0.03 at 2,000 bars) is far below
    RELIABLE_MAX_RHO_SE, so only the sample-size rule can make them unreliable."""
    bars = simulate_ohlc(
        n=n, trades=100, spread=0.02, volatility=0.01, rng=np.random.default_rng(3)
    )
    return bars[["Open", "High", "Low", "Close"]].to_numpy()


def test_reliable_boundary_on_complete_data():
    """Moment t uses bars t-1 and t, so N complete bars give N - 1 moments.

    The rule for complete data is unchanged: RELIABLE_MIN_BARS bars qualify,
    one bar fewer does not.
    """
    bars = _precise_bars(RELIABLE_MIN_BARS)
    full = edge_diagnostics(*bars.T)
    short = edge_diagnostics(*bars[:-1].T)
    assert RELIABLE_MIN_MOMENTS == RELIABLE_MIN_BARS - 1
    assert (full.n_bars, full.n_moments) == (RELIABLE_MIN_BARS, RELIABLE_MIN_BARS - 1)
    assert (short.n_bars, short.n_moments) == (
        RELIABLE_MIN_BARS - 1,
        RELIABLE_MIN_BARS - 2,
    )
    assert full.rho_hat_se <= RELIABLE_MAX_RHO_SE
    assert short.rho_hat_se <= RELIABLE_MAX_RHO_SE
    assert full.reliable and not short.reliable


def test_rows_of_missing_prices_do_not_count_toward_reliable():
    """Padding a short sample with all-NaN rows adds rows but no information.

    Reviewer's reproducer on #14: 1,000 bars (999 moments) padded with 1,000
    all-NaN rows. rho_hat and its SE are unchanged, so the flag must be too.
    """
    bars = simulate_ohlc(
        n=1000, trades=100, spread=0.02, volatility=0.01, rng=np.random.default_rng(0)
    )[["Open", "High", "Low", "Close"]].to_numpy()
    padded = np.vstack([bars, np.full((1000, 4), np.nan)])
    d, p = edge_diagnostics(*bars.T), edge_diagnostics(*padded.T)
    assert (d.n_bars, d.n_moments, d.reliable) == (1000, 999, False)
    assert (p.n_bars, p.n_moments, p.reliable) == (2000, 999, False)
    assert p.rho_hat == d.rho_hat and p.rho_hat_se == d.rho_hat_se


def test_internal_gap_removes_the_moments_on_both_sides():
    """A stretch of k missing bars removes k + 1 moments.

    2,100 complete bars have 2,099 moments. Blanking bars 1000-1199
    (k = 200) removes moments 1000-1200 (each needs its own bar and the one
    before), leaving 2,099 - 201 = 1,898 < RELIABLE_MIN_MOMENTS, although
    the input still has 2,100 >= RELIABLE_MIN_BARS rows.
    """
    bars = _precise_bars(2100)
    gappy = bars.copy()
    gappy[1000:1200] = np.nan
    d = edge_diagnostics(*gappy.T)
    assert (d.n_bars, d.n_moments) == (2100, 1898)
    assert d.rho_hat_se <= RELIABLE_MAX_RHO_SE
    assert not d.reliable
    assert edge_diagnostics(*bars.T).reliable  # the same bars without the gap


def test_docstring_examples_run():
    module = importlib.import_module("extension.diagnostics")
    result = doctest.testmod(module)
    assert result.attempted > 0
    assert result.failed == 0
