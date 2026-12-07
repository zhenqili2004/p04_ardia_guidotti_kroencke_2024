"""
Tests for `estimators.edge_paper`, the EDGE estimator written from the
equations of Ardia, Guidotti & Kroencke (2024) without reference to the
bidask source.

The installed `bidask` package is the oracle and `edge_paper` is the code
under test. `estimators.edge` (the in-repo copy of bidask) is compared too,
so that a disagreement can be traced to one side.

Tolerance: absolute 1e-10, the README's promise ("Our EDGE matches the
`bidask` package to 1e-10"), fixed before these tests were first run.
Hand-worked quantities use the same 1e-10, in units of 1e-4 (their prices
are exp(0.01 * x) for small numbers x, so squared spreads are O(1e-4)).

Sections
--------
1. Oracle agreement on the two reference fixtures (complete, and with
   missing values) and on samples from `simulations.simulate_ohlc` at low
   and high trade probabilities, for `sign=False` and `sign=True`.
2. Undefined and boundary cases: fewer than 3 bars, fewer than two periods
   with tau_t = 1, p_o = 0, p_c = 0, all prices missing, mismatched
   lengths; the smallest defined samples; zero moment variance (the
   Eq. 22 identity-weight fallback).
3. Missing values: random NaN patterns in short samples.
4. A hand-worked example: the four DGEs of Table 1, the Eq. (25) weights
   and S^2 (Eq. 23), then the same bars with a no-trade bar appended, which
   leaves the four DGEs unchanged (the point of Eq. 10).
"""

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from estimators import edge, edge_paper, paper_spread
from estimators.edge_paper import edge_paper_terms
from simulations import simulate_ohlc

bidask = pytest.importorskip(
    "bidask", reason="bidask package not installed; it is the oracle for these tests"
)

TOL = 1e-10
UNIT = 1e-4  # hand-worked squared spreads are compared in units of 0.01**2

FIXTURES = Path(__file__).parent.parent / "estimators" / "_fixtures"


def _columns(df: pd.DataFrame) -> tuple:
    return df["Open"], df["High"], df["Low"], df["Close"]


def _from_logs(*cols) -> list[np.ndarray]:
    """OHLC prices whose log prices are 0.01 times the given numbers."""
    return [np.exp(0.01 * np.asarray(col, dtype=float)) for col in cols]


# ===========================================================================
# 1. Oracle agreement
# ===========================================================================


@pytest.mark.parametrize("sign", [False, True])
@pytest.mark.parametrize("fixture", ["ohlc.csv", "ohlc-miss.csv"])
def test_fixture_matches_oracle(fixture: str, sign: bool):
    df = pd.read_csv(FIXTURES / fixture)
    ours = edge_paper(*_columns(df), sign=sign)
    assert np.isfinite(ours)
    assert ours == pytest.approx(bidask.edge(*_columns(df), sign=sign), abs=TOL)
    assert ours == pytest.approx(edge(*_columns(df), sign=sign), abs=TOL)


SIM_CASES = {
    "prob=1/390": dict(prob=1 / 390),  # about one trade a day; many no-trade days
    "prob=0.01": dict(prob=0.01),
    "prob=0.1": dict(prob=0.1),
    "prob=0.5": dict(prob=0.5),
    "prob=1": dict(prob=1.0),
    # Non-zero mean returns, so the de-meaning in Eq. (9) is not a no-op.
    "prob=0.05,drift,overnight": dict(prob=0.05, drift=0.01, overnight=0.01),
}


@lru_cache(maxsize=None)
def _simulated(case: str, seed: int) -> pd.DataFrame:
    return simulate_ohlc(n=1000, rng=np.random.default_rng(seed), **SIM_CASES[case])


@pytest.mark.parametrize("sign", [False, True])
@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("case", list(SIM_CASES))
def test_simulated_matches_oracle(case: str, seed: int, sign: bool):
    df = _simulated(case, seed)
    ours = edge_paper(*_columns(df), sign=sign)
    assert np.isfinite(ours)
    assert ours == pytest.approx(bidask.edge(*_columns(df), sign=sign), abs=TOL)
    assert ours == pytest.approx(edge(*_columns(df), sign=sign), abs=TOL)


# ===========================================================================
# 2. Undefined and boundary cases
# ===========================================================================

_NAN5 = [np.nan] * 5

UNDEFINED = {
    "no bars": ([], [], [], []),
    "one bar": ([0], [1], [-1], [0]),
    "two bars": ([0, 0.5], [1, 2], [-1, 0], [0, 1]),
    # h_t = l_t = c_{t-1} in every period: tau_t = 0 throughout.
    "no trading": ([0] * 6, [0] * 6, [0] * 6, [0] * 6),
    # tau_t = 1 only at t = 2; the next two bars sit at the previous close.
    "one period with tau=1": (
        [0, 0.5, 1, 1],
        [1, 2, 1, 1],
        [-1, 0, 1, 1],
        [0, 1, 1, 1],
    ),
    # Every bar is a single trade at a new price: o = h = l = c, so p_o = p_c = 0.
    "single-trade bars": ([0, 1, 2, 3, 4],) * 4,
    # Open equals high and low in every bar, close does not: p_o = 0, p_c > 0.
    "p_o = 0 only": ([0] * 6, [0] * 6, [0] * 6, [1, 0, 1, 0, 1, 0]),
    # Each bar has h = l = c at a new level, open elsewhere: p_c = 0, p_o > 0.
    "p_c = 0 only": ([0.5, 1.5, 2.5, 3.5, 4.5], *([0, 1, 2, 3, 4],) * 3),
    "all prices missing": (_NAN5, _NAN5, _NAN5, _NAN5),
}


@pytest.mark.parametrize("sign", [False, True])
@pytest.mark.parametrize("case", list(UNDEFINED))
def test_undefined_cases_are_nan(case: str, sign: bool):
    prices = _from_logs(*UNDEFINED[case])
    assert np.isnan(bidask.edge(*prices, sign=sign)), "oracle no longer returns NaN"
    assert np.isnan(edge_paper(*prices, sign=sign))
    assert all(np.isnan(v) for v in edge_paper_terms(*prices))


def test_mismatched_lengths_raise_like_oracle():
    o, h, l, c = [1.0, 1.0, 1.0, 1.0], [1.1] * 3, [0.9] * 4, [1.0] * 4  # noqa: E741
    with pytest.raises(ValueError):
        bidask.edge(np.array(o), np.array(h), np.array(l), np.array(c))
    with pytest.raises(ValueError):
        edge_paper(o, h, l, c)


SMALLEST_DEFINED = {
    "three bars": ([0, 2, 0], [10, 5, 3], [-10, -3, -2], [0, 1, 0]),
    # Exactly two periods with tau_t = 1, then two no-trade bars.
    "two periods with tau=1": (
        [0, 0.5, 1.2, 1.5, 1.5],
        [1, 2, 1.8, 1.5, 1.5],
        [-1, 0, 0.6, 1.5, 1.5],
        [0, 1, 1.5, 1.5, 1.5],
    ),
    # Three identical bars: every product is zero, so S^2 = 0.
    "identical bars": ([0] * 3, [1] * 3, [-1] * 3, [0] * 3),
}


@pytest.mark.parametrize("sign", [False, True])
@pytest.mark.parametrize("case", list(SMALLEST_DEFINED))
def test_smallest_defined_samples_match_oracle(case: str, sign: bool):
    prices = _from_logs(*SMALLEST_DEFINED[case])
    ours = edge_paper(*prices, sign=sign)
    assert np.isfinite(ours)
    assert ours == pytest.approx(bidask.edge(*prices, sign=sign), abs=TOL)


def _price_with_log(target: float) -> float:
    """A float price whose np.log is exactly `target` (searched ulp by ulp)."""
    start = np.exp(target)
    for direction in (np.inf, -np.inf):
        price = start
        for _ in range(64):
            if np.log(price) == target:
                return float(price)
            price = np.nextafter(price, direction)
    pytest.skip(f"no float price with log exactly {target!r} on this platform")


def test_zero_moment_variance_uses_identity_weights():
    """Var[x1] = Var[x2] = 0 exactly: Eq. (25) is 0/0, so w1 = w2 = 1/2 (Eq. 22, W = I).

    Three bars around a price of e^5, built so that o_2 = c_1 = eta_2 and
    o_3 = c_2 = eta_1 hold exactly in floating point. Then (pi_o = pi_c = -4)
    x_{1,t} = 1.5e-4 and x_{2,t} = 0 in both periods; the identity-weight
    estimate is S^2 = 0.75e-4.
    """
    p = _price_with_log
    h1, l1, h2, l2 = p(5.03), p(4.98), p(5.04), p(5.00)
    eta1 = (np.log(h1) + np.log(l1)) / 2
    eta2 = (np.log(h2) + np.log(l2)) / 2
    o = np.array([p(5.0), p(eta2), p(eta1)])
    h = np.array([h1, h2, p(5.03)])
    l = np.array([l1, l2, p(4.99)])  # noqa: E741
    c = np.array([p(eta2), p(eta1), p(5.0)])

    terms = edge_paper_terms(o, h, l, c)
    assert (terms.w1, terms.w2) == (0.5, 0.5)
    assert terms.s2 / UNIT == pytest.approx(0.75, abs=TOL)
    for sign in (False, True):
        assert edge_paper(o, h, l, c, sign=sign) == pytest.approx(
            bidask.edge(o, h, l, c, sign=sign), abs=TOL
        )


# ===========================================================================
# 3. Missing values: random NaN patterns in short samples
# ===========================================================================


def _periods_with_moments(prices: np.ndarray) -> int:
    """Number of periods t >= 2 at which x_{1,t} and x_{2,t} are defined.

    Both moments use o_t, h_t, l_t and h_{t-1}, l_{t-1}, c_{t-1}.
    """
    present = ~np.isnan(prices)
    current = present[1:, 0] & present[1:, 1] & present[1:, 2]
    previous = present[:-1, 1] & present[:-1, 2] & present[:-1, 3]
    return int(np.count_nonzero(current & previous))


def test_random_missing_values_match_oracle():
    """Short simulated samples with random NaNs agree with bidask.

    NaN versus finite must always agree. Values are compared whenever at
    least two periods carry moments. With exactly one, Var[x1] = Var[x2] = 0
    in exact arithmetic and Eq. (25) is 0/0; edge_paper then uses equal
    weights, while bidask's weights come from floating-point round-off in
    its variances (moving one price by one ulp brings bidask to the
    equal-weight value), so those values are not compared.
    """
    rng = np.random.default_rng(20241210)
    compared = 0
    for _ in range(2000):
        df = simulate_ohlc(
            n=int(rng.integers(3, 9)),
            trades=int(rng.choice([2, 5, 30])),
            prob=float(rng.choice([0.05, 0.3, 1.0])),
            rng=rng,
        )
        prices = df.to_numpy(dtype=float)
        prices[rng.random(prices.shape) < rng.choice([0.0, 0.1, 0.3])] = np.nan
        for sign in (False, True):
            ours = edge_paper(*prices.T, sign=sign)
            theirs = bidask.edge(*prices.T, sign=sign)
            assert np.isnan(ours) == np.isnan(theirs), prices
            if np.isnan(theirs) or _periods_with_moments(prices) < 2:
                continue
            assert ours == pytest.approx(theirs, abs=TOL), prices
            compared += 1
    assert compared > 1000  # the comparison is not vacuous


# ===========================================================================
# 4. Hand-worked example (log prices in units of 0.01)
# ===========================================================================
#
#   bar   o   h   l   c   eta
#    1    0   2  -2   1    0
#    2    1   3  -1   2    1
#    3    2   2   0   1    1
#    4    0   1  -1   0    0
#
# Periods t = 2, 3, 4 all have tau_t = 1, so E[tau] = 1 and Eq. (9) just
# subtracts the sample mean.
#
#   P[o != h, tau = 1] = 2/3 (o_3 = h_3), P[o != l, tau = 1] = 1
#       -> p_o = 5/3, pi_o = -24/5
#   P[c_{t-1} != h_{t-1}, tau = 1] = P[c_{t-1} != l_{t-1}, tau = 1] = 1
#       -> p_c = 2, pi_c = -4
#
#   first factor     raw          de-meaned
#   eta_t - o_t      0 -1  0      1/3 -2/3  1/3
#   eta_t - c_{t-1}  0 -1 -1      2/3 -1/3 -1/3
#   o_t - c_{t-1}    0  0 -1      1/3  1/3 -2/3
#
#   second factor    o_t - eta_{t-1}: 1 1 -1, o_t - c_{t-1}: 0 0 -1,
#                    c_{t-1} - eta_{t-1}: 1 1 0
#
#   OHL : mean(1/3, -2/3, -1/3) = -2/9  -> S^2 = -24/5 * -2/9 = 16/15
#   OHLC: mean(0, 0, -1/3)      = -1/9  -> S^2 = 8/15
#   CHL : mean(2/3, -1/3, 0)    =  1/9  -> S^2 = -4 * 1/9 = -4/9
#   CHLO: mean(1/3, 1/3, 0)     =  2/9  -> S^2 = -8/9
#
#   x_1 = (-32, 34, 12)/15, mean 14/45;  x_2 = (-10, -10, 12)/15, mean -8/45
#   squared deviations: x_1 -> 20328, x_2 -> 2904 (common factor 1/2025)
#   w_1 = 2904/23232 = 1/8, w_2 = 7/8
#   S^2 = 1/8 * 14/45 - 7/8 * 8/45 = -7/60

HAND_LOGS = ([0, 1, 2, 0], [2, 3, 2, 1], [-2, -1, 0, -1], [1, 2, 1, 0])


def test_hand_worked_dges_weights_and_s2():
    prices = _from_logs(*HAND_LOGS)
    t = edge_paper_terms(*prices)

    assert t.pi_o == pytest.approx(-24 / 5, abs=TOL)
    assert t.pi_c == pytest.approx(-4, abs=TOL)
    assert t.ohl / UNIT == pytest.approx(16 / 15, abs=TOL)
    assert t.ohlc / UNIT == pytest.approx(8 / 15, abs=TOL)
    assert t.chl / UNIT == pytest.approx(-4 / 9, abs=TOL)
    assert t.chlo / UNIT == pytest.approx(-8 / 9, abs=TOL)
    assert t.w1 == pytest.approx(1 / 8, abs=TOL)
    assert t.w2 == pytest.approx(7 / 8, abs=TOL)
    assert t.s2 / UNIT == pytest.approx(-7 / 60, abs=TOL)

    root = 0.01 * np.sqrt(7 / 60)
    assert edge_paper(*prices) == pytest.approx(root, abs=TOL)
    assert edge_paper(*prices, sign=True) == pytest.approx(-root, abs=TOL)
    assert paper_spread(edge_paper(*prices, sign=True)) == 0.0  # Eq. (26)
    for sign in (False, True):
        assert edge_paper(*prices, sign=sign) == pytest.approx(
            bidask.edge(*prices, sign=sign), abs=TOL
        )


def test_hand_worked_no_trade_bar_leaves_dges_unchanged():
    """Append bar 5 = (0, 0, 0, 0), a no-trade bar at the previous close.

    tau_5 = 0, so E[tau] = 3/4 and Eq. (9) subtracts tau_t * E[r] / (3/4):
    the de-meaned first factors are the ones above plus a 0, and every
    product at t = 5 is 0. Each mean is scaled by 3/4 and each probability
    too (p_o = 5/4, p_c = 3/2), so pi_o = -32/5 and pi_c = -16/3 rescale by
    4/3, and the four DGEs are unchanged. The weights do change:
    x_1 = (-128, 136, 48, 0)/45, x_2 = (-40, -40, 48, 0)/45, squared
    deviations 36400 and 5248, w_1 = 328/2603, and
    S^2 = (328 * 14 - 2275 * 8) / (45 * 2603) = -1512/13015.
    """
    prices = _from_logs(*(col + [0] for col in HAND_LOGS))
    t = edge_paper_terms(*prices)

    assert t.pi_o == pytest.approx(-32 / 5, abs=TOL)
    assert t.pi_c == pytest.approx(-16 / 3, abs=TOL)
    assert t.ohl / UNIT == pytest.approx(16 / 15, abs=TOL)
    assert t.ohlc / UNIT == pytest.approx(8 / 15, abs=TOL)
    assert t.chl / UNIT == pytest.approx(-4 / 9, abs=TOL)
    assert t.chlo / UNIT == pytest.approx(-8 / 9, abs=TOL)
    assert t.w1 == pytest.approx(328 / 2603, abs=TOL)
    assert t.s2 / UNIT == pytest.approx(-1512 / 13015, abs=TOL)
    for sign in (False, True):
        assert edge_paper(*prices, sign=sign) == pytest.approx(
            bidask.edge(*prices, sign=sign), abs=TOL
        )
