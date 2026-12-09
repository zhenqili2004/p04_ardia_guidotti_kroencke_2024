"""
Tests for all bid-ask spread estimators in `src/estimators/`:
EDGE (and its rolling / expanding variants), Roll (1984),
Corwin-Schultz (2012), Abdi-Ranaldo (2017).

Section 1 is adapted from bidask (https://github.com/eguidotti/bidask),
(c) 2024 Emanuele Guidotti, MIT License; see
estimators/LICENSE-bidask.txt. Ported from python/tests/test_edge.py.

The file is organised in three sections:

1. EDGE reference tests
   Adapted to read the two reference OHLC CSVs from `estimators/_fixtures/` instead of fetching
   them over the network, so CI is self-contained.

2. EDGE oracle differential tests
   Our implementation (src/estimators), written from the equations of
   Ardia-Guidotti-Kroencke (2024) as PROJECT_SPEC.md §2 requires, must
   match the installed `bidask` package within 1e-10 on the reference
   fixture. (Until the rewrite this comparison was tautological: the
   first version was a port of bidask.) More oracle comparisons are in
   test_edge_vs_bidask.py and test_edge_moments.py.

3. Competitor estimator tests
   Roll / CS / AR have no bidask-package oracle (the package ships only
   EDGE), so we validate with:
     - snapshot tests on the reference fixture (regression protection,
       tolerance fixed at 1e-12 before any Monte Carlo was run)
     - NaN-on-too-few-observations contract
     - ValueError on length-mismatched inputs
     - flat-price degenerate case (result must be 0 or NaN, not garbage)
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from estimators import (
    abdi_ranaldo,
    corwin_schultz,
    edge,
    edge_expanding,
    edge_rolling,
    paper_spread,
    roll,
)

FIXTURES = Path(__file__).parent.parent / "estimators" / "_fixtures"
df = pd.read_csv(FIXTURES / "ohlc.csv")
df_miss = pd.read_csv(FIXTURES / "ohlc-miss.csv")


# ===========================================================================
# 1. EDGE reference tests (ported from upstream bidask test suite)
# ===========================================================================


def test_edge():
    """Compares the `edge` function to the known test case."""
    estimate = edge(df.Open, df.High, df.Low, df.Close)
    assert estimate == pytest.approx(0.0101849034905478)

    estimate = edge(df.Open[0:10], df.High[0:10], df.Low[0:10], df.Close[0:10], True)
    assert estimate == pytest.approx(-0.016889917516422)

    estimate = edge(df_miss.Open, df_miss.High, df_miss.Low, df_miss.Close)
    assert estimate == pytest.approx(0.01013284969780197)

    assert np.isnan(
        edge(
            [18.21, 17.61, 17.61],
            [18.21, 17.61, 17.61],
            [17.61, 17.61, 17.61],
            [17.61, 17.61, 17.61],
        )
    )


@pytest.mark.parametrize("window", [1, 2, 3, 4, 42, 1000])
@pytest.mark.parametrize("sign", [True, False])
@pytest.mark.parametrize("step", [1, 2, 5, 10])
def test_edge_rolling(window: int, step: int, sign: bool):
    """Rolling vectorized implementation must match the per-window loop."""
    rolling_estimates = edge_rolling(df=df, window=window, step=step, sign=sign)
    assert isinstance(rolling_estimates, pd.Series)

    expected_estimates = []
    for t in range(0, len(df), step):
        t1 = t + 1
        t0 = t1 - window
        expected_estimates.append(
            edge(
                df.Open.values[t0:t1],
                df.High.values[t0:t1],
                df.Low.values[t0:t1],
                df.Close.values[t0:t1],
                sign=sign,
            )
            if t0 >= 0
            else np.nan
        )

    np.testing.assert_allclose(
        actual=rolling_estimates,
        desired=expected_estimates,
        rtol=1e-8,
        atol=1e-8,
        err_msg="Rolling estimates do not match expected estimates",
    )


@pytest.mark.parametrize("min_periods", [0, 1, 2, 3, 42, 1000])
@pytest.mark.parametrize("sign", [True, False])
def test_edge_expanding(min_periods: int, sign: bool):
    """Expanding vectorized implementation must match the per-window loop."""
    expanding_estimates = edge_expanding(df=df, min_periods=min_periods, sign=sign)
    assert isinstance(expanding_estimates, pd.Series)

    expected_estimates = []
    for t in range(0, len(df)):
        t1 = t + 1
        expected_estimates.append(
            edge(
                df.Open.values[0:t1],
                df.High.values[0:t1],
                df.Low.values[0:t1],
                df.Close.values[0:t1],
                sign=sign,
            )
            if t1 >= min_periods
            else np.nan
        )

    np.testing.assert_allclose(
        actual=expanding_estimates,
        desired=expected_estimates,
        rtol=1e-8,
        atol=1e-8,
        err_msg="Expanding estimates do not match expected estimates",
    )


# ===========================================================================
# 2. EDGE oracle differential tests (vs. installed `bidask` package)
# ===========================================================================
# Load-bearing since EDGE was rewritten from the paper's equations (before
# that, the code was a port of bidask and these tests were tautological).
# Tolerance (1e-10) was fixed here before the independent implementation.

bidask_pkg = pytest.importorskip(
    "bidask",
    reason="bidask package not installed; skipping oracle differential test",
)


def test_edge_matches_bidask_package():
    """Our edge() must match bidask.edge() on the reference fixture."""
    ours = edge(df.Open, df.High, df.Low, df.Close)
    theirs = bidask_pkg.edge(df.Open, df.High, df.Low, df.Close)
    assert ours == pytest.approx(theirs, abs=1e-10)


@pytest.mark.parametrize("window", [2, 21, 252])
def test_edge_rolling_matches_bidask_package(window: int):
    """Our edge_rolling() must match bidask.edge_rolling() on the reference fixture."""
    ours = edge_rolling(df=df, window=window)
    theirs = bidask_pkg.edge_rolling(df=df, window=window)
    np.testing.assert_allclose(ours, theirs, rtol=1e-10, atol=1e-10)


def test_edge_expanding_matches_bidask_package():
    """Our edge_expanding() must match bidask.edge_expanding() on the reference fixture."""
    ours = edge_expanding(df=df, min_periods=21)
    theirs = bidask_pkg.edge_expanding(df=df, min_periods=21)
    np.testing.assert_allclose(ours, theirs, rtol=1e-10, atol=1e-10)


# ===========================================================================
# 3. Competitor estimators: Roll (1984), Corwin-Schultz (2012), Abdi-Ranaldo (2017)
# ===========================================================================

# --- 3a. Hand-worked exact examples -----------------------------------------
# Expected values derived on paper from each estimator's defining formula,
# so the tests are independent of the implementation they check (the
# previous "snapshot" tests just pinned whatever the current code produced,
# which only detects regressions, not correctness).
# Tolerance uses `rel=1e-12` throughout; derivations are in the test
# comments.


def test_roll_exact_closed_form():
    """close = [1, 2, 1, 2] -> dc = [ln2, -ln2, ln2].

    Sample cov of (dc[1:], dc[:-1]) with ddof=1 and two pairs:
        mean(dc[1:]) = mean(dc[:-1]) = 0,
        cov = ((-ln2)(ln2) + (ln2)(-ln2)) / (2-1) = -2(ln2)^2.
    Roll = 2 sqrt(-cov) = 2 sqrt(2) ln2.
    """
    close = [1.0, 2.0, 1.0, 2.0]
    expected = 2.0 * np.sqrt(2.0) * np.log(2.0)
    assert roll(close, close, close, close) == pytest.approx(expected, rel=1e-12)


def test_roll_nonneg_covariance_returns_zero():
    """close = [1, 2, 4, 8] -> dc = [ln2, ln2, ln2], sample cov = 0.

    A1 change: ``cov >= 0`` returns 0.0 (defined estimator with S^2 <= 0,
    per Ardia-Guidotti-Kroencke 2024 Table 2 convention) rather than NaN.
    """
    close = [1.0, 2.0, 4.0, 8.0]
    assert roll(close, close, close, close) == 0.0


def test_corwin_schultz_repeated_window_closed_form():
    """Two-day window with H = [2, 2], L = [1, 1]:

        beta  = (ln 2)^2 + (ln 2)^2 = 2 (ln 2)^2
        gamma = (ln 2)^2                         (max H = 2, min L = 1)
        K     = 3 - 2 sqrt(2) = (sqrt(2) - 1)^2
        (sqrt(2 beta) - sqrt(beta)) / K
              = (2 - sqrt(2)) ln2 / K
              = ln2 * (2 + sqrt(2))              (algebra: (2-sqrt(2))/K = 2+sqrt(2))
        sqrt(gamma / K)
              = ln2 / sqrt(K) = ln2 * (sqrt(2) + 1)
        alpha = ln2 * ((2 + sqrt(2)) - (sqrt(2) + 1)) = ln2.
        e^alpha = 2, so S_t = 2(2-1)/(1+2) = 2/3.

    With one 2-day window, the mean S_t is 2/3 exactly.
    """
    expected = 2.0 / 3.0
    got = corwin_schultz([0, 0], [2, 2], [1, 1], [0, 0], clip_negative=False)
    assert got == pytest.approx(expected, rel=1e-12)


def test_corwin_schultz_negative_alpha_kept_when_not_clipped():
    """Two-day window with H = [2, 4], L = [1, 2]:

        beta  = (ln 2)^2 + (ln 2)^2 = 2 (ln 2)^2        (daily ranges both ln 2)
        gamma = (ln 4)^2           = 4 (ln 2)^2         (max H = 4, min L = 1)
        alpha = ln2 * (2 + sqrt(2)) - 2 ln2 * (sqrt(2) + 1)
              = ln2 * ((2 + sqrt(2)) - (2 sqrt(2) + 2))
              = -sqrt(2) ln2.
        e^alpha = 2^(-sqrt(2)); S_t = 2(2^(-sqrt(2)) - 1) / (1 + 2^(-sqrt(2))).

    With ``clip_negative=False`` (the new default), the signed mean is kept.
    With ``clip_negative=True``, negative two-day spreads are set to zero
    before averaging, so the mean is 0.
    """
    u = 2.0 ** (-np.sqrt(2.0))
    expected_signed = 2.0 * (u - 1.0) / (1.0 + u)
    assert expected_signed < 0
    got_signed = corwin_schultz([0, 0], [2, 4], [1, 2], [0, 0], clip_negative=False)
    assert got_signed == pytest.approx(expected_signed, rel=1e-12)
    got_clipped = corwin_schultz([0, 0], [2, 4], [1, 2], [0, 0], clip_negative=True)
    assert got_clipped == 0.0


def test_corwin_schultz_overnight_does_not_mutate_day_t():
    """In-place overnight shift regression (PR #19 review).

    Three days where only window (1, 2) has an overnight gap (close_1 is
    above day 2's high; close_2 lies inside day 3's range). Window
    (2, 3) must then use day 2's ORIGINAL log high/low, not whatever
    window (1, 2) shifted them to. The earlier revision shifted
    ``h[1:]`` and ``l[1:]`` in place, so window (2, 3)'s "day t" silently
    picked up the shift from the previous window and collapsed the CS
    estimate towards zero under thin trading. Jimmy's Panel B numbers on
    PR #19 made the bug obvious; this test pins it so it stays fixed.

    Expected value is computed window-by-window with the same log-space
    convention as ``r/R/cs.R`` (shift is the max/min of ``log c_t -
    log h_{t+1}`` / ``log c_t - log l_{t+1}``; beta uses unshifted
    daily log ranges; gamma combines shifted day t+1 with unshifted day t).
    """
    h = np.array([1.1, 1.1, 1.2])
    low = np.array([0.9, 0.9, 0.8])
    c = np.array([2.0, 1.0, 1.0])

    got = corwin_schultz([0, 0, 0], h, low, c, overnight_adjust=True, clip_negative=False)

    k = 3.0 - 2.0 * np.sqrt(2.0)

    def _s_t_window(h_t, l_t, h_tp1, l_tp1, c_t):
        lh_t, ll_t = np.log(h_t), np.log(l_t)
        lh_tp1, ll_tp1 = np.log(h_tp1), np.log(l_tp1)
        lc_t = np.log(c_t)
        gap = max(0.0, lc_t - lh_tp1) + min(0.0, lc_t - ll_tp1)
        ah_tp1, al_tp1 = lh_tp1 + gap, ll_tp1 + gap
        beta = (lh_t - ll_t) ** 2 + (lh_tp1 - ll_tp1) ** 2
        gamma = (max(ah_tp1, lh_t) - min(al_tp1, ll_t)) ** 2
        alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
        return 2.0 * (np.exp(alpha) - 1.0) / (1.0 + np.exp(alpha))

    # Window (1, 2) with gap; window (2, 3) uses day 2 unshifted and day 3
    # without a gap (close_2 is already inside day 3's range).
    expected = 0.5 * (
        _s_t_window(h[0], low[0], h[1], low[1], c[0])
        + _s_t_window(h[1], low[1], h[2], low[2], c[1])
    )
    assert got == pytest.approx(expected, rel=1e-12)


def test_abdi_ranaldo_two_day_closed_form():
    """Two-day prices h = [4, 4], l = [1, 1], c = [4, 1]:

        log h = log l = log c for day 1 at c = 4:
            c_0 = ln 4 = 2 ln 2, eta_0 = (ln 4 + ln 1)/2 = ln 2,
            eta_1 = (ln 4 + ln 1)/2 = ln 2,
        inner[0] = (c_0 - eta_0)(c_0 - eta_1) = (ln 2)(ln 2) = (ln 2)^2,
        s^2 = 4 * (ln 2)^2,
        AR = sqrt(max(0, 4 (ln 2)^2)) = 2 ln 2.
    """
    expected = 2.0 * np.log(2.0)
    got = abdi_ranaldo([0, 0], [4.0, 4.0], [1.0, 1.0], [4.0, 1.0])
    assert got == pytest.approx(expected, rel=1e-12)


def test_abdi_ranaldo_nonpositive_inner_returns_zero():
    """Two-day prices h = [2, 4], l = [1, 2], c = [2, 10]:

        log h = [ln 2, 2 ln 2], log l = [0, ln 2], log c = [ln 2, ln 10],
        eta = [ln 2 / 2, 1.5 ln 2].
        inner[0] = (ln 2 - ln 2/2)(ln 2 - 1.5 ln 2)
                 = (0.5 ln 2)(-0.5 ln 2) = -0.25 (ln 2)^2,
        s^2 = 4 * (-0.25 (ln 2)^2) = -(ln 2)^2 < 0,
        AR = sqrt(max(0, -(ln 2)^2)) = 0.
    """
    got = abdi_ranaldo([0, 0], [2.0, 4.0], [1.0, 2.0], [2.0, 10.0])
    assert got == 0.0


# --- 3c. paper_spread and the Monte Carlo wiring ----------------------------
# edge() returns the bidask convention (sqrt(|s2|)); the paper's Eq. (26)
# convention lives in paper_spread. Monte Carlo must call paper_spread so
# its EDGE column reports the paper's number, not the absolute-value one.


def test_paper_spread_maps_negative_signed_root_to_zero():
    """Equivalence of ``max(0, signed_root)`` with ``sqrt(max(s2, 0))``.

    For any s2, the signed root is ``sign(s2) * sqrt(|s2|)``. If s2 < 0 the
    signed root is negative, so ``max(0, ·)`` returns 0 = sqrt(max(s2, 0)).
    If s2 >= 0, the signed root equals sqrt(|s2|) = sqrt(max(s2, 0)).
    """
    assert paper_spread(0.01) == 0.01
    assert paper_spread(-0.02) == 0.0
    assert paper_spread(0.0) == 0.0
    # NaN propagates.
    assert np.isnan(paper_spread(np.nan))


def test_monte_carlo_edge_uses_paper_spread_on_negative_s2():
    """MC's ESTIMATORS["EDGE"] must apply Eq. (26); flat bars give s2 < 0 easily.

    Imports done inside the test to avoid making test_estimators.py depend
    on the simulations module at import time.
    """
    from simulations.monte_carlo import ESTIMATORS  # noqa

    # Construct a short OHLC series where edge_moments().s2 is negative, so
    # bidask-convention sqrt(|s2|) returns a positive spread while the paper's
    # sqrt(max(s2, 0)) returns 0. The flat-ish three-row input from test_edge
    # is a documented edge() = NaN case; use a slice of the real fixture where
    # s2 happens to go negative instead.
    neg_slice = df.iloc[:10]
    assert edge(neg_slice.Open, neg_slice.High, neg_slice.Low, neg_slice.Close, sign=True) < 0
    # Bidask convention: positive.
    assert edge(neg_slice.Open, neg_slice.High, neg_slice.Low, neg_slice.Close) > 0
    # MC's EDGE column must be 0 (paper's convention via paper_spread).
    assert ESTIMATORS["EDGE"](neg_slice) == 0.0


# --- 3b. Argument / shape validation ----------------------------------------


@pytest.mark.parametrize(
    "fn", [roll, corwin_schultz, abdi_ranaldo], ids=["roll", "cs", "ar"]
)
def test_too_few_observations_returns_nan(fn):
    assert np.isnan(fn([1.0], [1.0], [1.0], [1.0]))


@pytest.mark.parametrize("fn", [corwin_schultz, abdi_ranaldo], ids=["cs", "ar"])
def test_length_mismatch_raises(fn):
    with pytest.raises(ValueError):
        fn(open=[1, 2, 3], high=[1, 2, 3], low=[1, 2], close=[1, 2, 3])


# --- 3c. Flat-price degenerate case -----------------------------------------
# When high == low == close every day there is no high-low range and no
# serial-covariance signal. Each estimator should return either 0 (after
# non-negativity clipping) or NaN rather than silently returning garbage.


@pytest.mark.parametrize(
    "fn", [roll, corwin_schultz, abdi_ranaldo], ids=["roll", "cs", "ar"]
)
def test_flat_prices(fn):
    n = 50
    o = h = lo = c = np.full(n, 100.0)
    result = fn(o, h, lo, c)
    assert np.isnan(result) or result == pytest.approx(0.0, abs=1e-12)
