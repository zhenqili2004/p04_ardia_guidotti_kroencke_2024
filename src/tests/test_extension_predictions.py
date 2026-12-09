"""
Smoke tests: the derived predictions hold on single simulated paths.

These are quick checks that the simulator, EDGE's moments and the formulas
in `extension.predictions` fit together. The formal checks run on the
experiment outputs (`extension.verdicts`), with hundreds of trials per cell.

Tolerances are the pre-registered ones from `extension.criteria`, never a
looser number. Each design is sized so that the tolerance is at least four
standard deviations of the statistic away from its expected value; a
failure then points to a bug, not to bad luck. The standard deviations in
the comments were measured over 20 to 40 independent seeds of the same
design (other seeds than the ones used here), and checked against the
formula where there is one. Designs: spread 1%, 50 trades per
bar, spread / volatility = 2, so that sampling noise is small.
"""

import doctest

import numpy as np
import pytest

from extension import criteria, edge_diagnostics
from extension import predictions as pr
from simulations import simulate_ohlc_violations

S = 0.01
DESIGN = {"trades": 50, "spread": S, "volatility": S / 2}


def _run(n, seed, **switches):
    bars, truth = simulate_ohlc_violations(
        n=n, **DESIGN, **switches, return_truth=True, rng=np.random.default_rng(seed)
    )
    return edge_diagnostics(bars.Open, bars.High, bars.Low, bars.Close), truth


def _rel_error(s2, predicted):
    return abs(s2 / predicted - 1.0)


# ---------------------------------------------------------------------------
# Formulas
# ---------------------------------------------------------------------------
def test_order_splitting_formula_without_splitting_is_s_squared():
    assert pr.order_splitting_s2(S, w2=0.6, rho_b=0.0) == pytest.approx(S**2)
    assert pr.order_splitting_s2(S, w2=0.6, rho_b=0.5) == pytest.approx(0.7 * S**2)


@pytest.mark.parametrize("prob", [0.25, 0.5])
def test_boundary_gap_and_correlation_match_the_simulator(prob):
    """
    Under time persistence the boundary gap is length-biased: E[Delta] =
    (2 - p) / p and E[rho^Delta] = p^2 rho / (1 - rho (1 - p))^2.

    8,000 bars: sd of the mean gap is sqrt(2 (1 - p) / p^2 / n) = 0.055
    (p = 0.25) and 0.022 (p = 0.5); calibration when the test was written
    (November 2026, 40 other seeds): 0.052 and 0.018, and 0.0013 and 0.0016
    for rho_b_expected.
    """
    _, truth = simulate_ohlc_violations(
        n=8000,
        trades=100,
        prob=prob,
        rho=0.5,
        persistence="time",
        return_truth=True,
        rng=np.random.default_rng(7),
    )
    assert truth["boundary_gap_mean"] == pytest.approx(
        pr.boundary_gap_mean(prob), abs=0.3
    )
    assert truth["rho_b_expected"] == pytest.approx(
        pr.boundary_rho_time(0.5, prob), abs=0.02
    )


def test_trade_persistence_keeps_rho_at_the_boundary():
    _, truth = simulate_ohlc_violations(
        n=500,
        trades=100,
        prob=0.25,
        rho=0.5,
        persistence="trade",
        return_truth=True,
        rng=np.random.default_rng(7),
    )
    assert truth["rho_b_expected"] == 0.5


def test_docstring_examples_run():
    result = doctest.testmod(pr)
    assert result.attempted > 0
    assert result.failed == 0


def test_applicable_prediction_follows_criteria():
    keys = set(criteria.PREDICTIONS)
    assert keys == set(pr.PREDICTION_KEYS)
    off = {
        "alpha": 0.0,
        "auction_open": False,
        "auction_close": False,
        "has_tick": False,
    }
    assert pr.applicable_prediction(rho=0.3, **off) == "order_splitting"
    assert pr.applicable_prediction(rho=0.0, **{**off, "alpha": 0.5}) == "price_impact"
    assert (
        pr.applicable_prediction(rho=0.0, **{**off, "auction_open": True})
        == "open_auction"
    )
    # Designs with no derived prediction.
    assert pr.applicable_prediction(rho=0.5, **{**off, "auction_open": True}) is None
    assert pr.applicable_prediction(rho=0.0, **{**off, "auction_close": True}) is None
    assert pr.applicable_prediction(rho=0.0, **{**off, "has_tick": True}) is None


# ---------------------------------------------------------------------------
# Single-path smoke tests
# ---------------------------------------------------------------------------
def test_no_splitting_rho_hat_near_zero_and_edge_near_s():
    """rho = 0, 10,000 bars: rho_hat tracks rho_b and EDGE follows its prediction."""
    d, truth = _run(10_000, seed=1)
    assert (
        abs(d.rho_hat - truth["rho_b_realized"]) <= criteria.RHO_HAT_MAX_ABS_MEDIAN_BIAS
    )
    predicted = pr.order_splitting_s2(S, d.w2, truth["rho_b_realized"])
    assert _rel_error(d.s2, predicted) <= criteria.PREDICTION_MAX_REL_ERROR_S2


def test_order_splitting_rho_hat_tracks_rho_b_and_edge_follows_prediction():
    """rho = 0.5, 10,000 bars: rho_hat tracks rho_b and EDGE follows its prediction."""
    d, truth = _run(10_000, seed=2, rho=0.5)
    assert (
        abs(d.rho_hat - truth["rho_b_realized"]) <= criteria.RHO_HAT_MAX_ABS_MEDIAN_BIAS
    )
    predicted = pr.order_splitting_s2(S, d.w2, truth["rho_b_realized"])
    assert _rel_error(d.s2, predicted) <= criteria.PREDICTION_MAX_REL_ERROR_S2
    # And EDGE is biased down, as derived.
    assert d.s2 < S**2


def test_price_impact_edge_near_s_sqrt_one_minus_alpha():
    """alpha = 0.5, 80,000 bars (impact adds noise): EDGE follows its prediction."""
    d, _ = _run(80_000, seed=3, alpha=0.5)
    assert (
        _rel_error(d.s2, pr.price_impact_s2(S, 0.5))
        <= criteria.PREDICTION_MAX_REL_ERROR_S2
    )


def test_open_auction_edge_near_s_over_sqrt_two():
    """Opening auction, 10,000 bars: EDGE follows its prediction."""
    d, _ = _run(10_000, seed=4, auction_open=True)
    assert (
        _rel_error(d.s2, pr.open_auction_s2(S)) <= criteria.PREDICTION_MAX_REL_ERROR_S2
    )
