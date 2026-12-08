"""Tests for ``simulations.figure3``.

Figure 3 (Ardia-Guidotti-Kroencke 2024, p. 8) plots the standard deviation of
monthly spread estimates against the true spread, for 8 estimators. Unlike
Table 2, the paper does not publish numerical cells for Figure 3 (only a
plot), so there is no decimal-precision pin for the full run. The tests
below cover:

- the design grid matches the paper's description (16 spreads 0.5-8%,
  21 days x 390 minutes, prob = 1, 8-estimator legend swapping Roll -> GMM);
- the per-month estimator wiring is sane on tiny deterministic input;
- the summary shape is correct; and
- EDGE's convention (paper Eq. 26 zero-floor) is applied through
  ``paper_spread``, by comparing against the raw ``edge()`` output on an
  input whose signed s2 is negative.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from estimators import edge
from simulations.figure3 import (
    FIGURE3_ESTIMATORS,
    FIGURE3_SPREADS,
    _dge_spread,
    make_figure,
    monthly_estimates,
    run_figure3,
    summarise,
)

# Hand-worked 4-bar example from ``edge_moments`` docstring; same one
# ``test_table2.py`` relies on.
_LOGP_PCT = np.array(
    [[0, 4, -2, 2], [3, 5, -1, 1], [0, 3, -3, -1], [-2, 2, -4, 1]]
)
_O, _H, _L, _C = np.exp(_LOGP_PCT.T / 100)
_HAND_DF = pd.DataFrame({"Open": _O, "High": _H, "Low": _L, "Close": _C})


# ---------------------------------------------------------------------------
# Design pins: grid shape matches the paper
# ---------------------------------------------------------------------------
def test_figure3_spread_grid_is_16_points_from_half_percent_to_eight_percent():
    """Paper's Figure 3 scans spreads ~0.5-8% as a near-continuous curve."""
    assert len(FIGURE3_SPREADS) == 16
    assert FIGURE3_SPREADS[0] == pytest.approx(0.005)
    assert FIGURE3_SPREADS[-1] == pytest.approx(0.08)
    # Spacing is 0.5 percentage points throughout.
    diffs = np.diff(FIGURE3_SPREADS)
    assert np.allclose(diffs, 0.005)


def test_figure3_estimator_set_swaps_roll_for_gmm_vs_table2():
    """Paper's Figure 3 legend has 8 lines: EDGE, AR, OHL, OHLC, GMM, CS, CHL, CHLO.

    Note that Roll — which Table 2 includes — is absent, and GMM (Eq. 22
    with identity weighting) takes its place.
    """
    assert set(FIGURE3_ESTIMATORS) == {
        "EDGE", "AR", "OHL", "OHLC", "GMM", "CS", "CHL", "CHLO"
    }
    assert "Roll" not in FIGURE3_ESTIMATORS
    assert "GMM" in FIGURE3_ESTIMATORS
    assert len(FIGURE3_ESTIMATORS) == 8


def test_figure3_spreads_are_a_superset_of_table2_spreads():
    """0.5%, 1%, 3%, 5%, 8% (the Table 2 spreads) all appear in Figure 3."""
    for s in (0.005, 0.01, 0.03, 0.05, 0.08):
        assert any(abs(fs - s) < 1e-9 for fs in FIGURE3_SPREADS), (
            f"spread {s} missing from FIGURE3_SPREADS"
        )


# ---------------------------------------------------------------------------
# Per-month estimator wiring
# ---------------------------------------------------------------------------
def test_monthly_estimates_returns_all_eight_names():
    est = monthly_estimates(_HAND_DF)
    assert set(est.keys()) == set(FIGURE3_ESTIMATORS)


def test_monthly_estimates_edge_applies_paper_zero_floor():
    """On the 10-bar reference slice EDGE's signed s2 is negative, so
    ``paper_spread(edge(sign=True))`` must be 0 while ``edge(sign=False)``
    returns a positive sqrt(|s2|). Figure 3 reports the former (paper's
    convention)."""
    # Use the first 10 rows of the author's reference fixture, same input
    # ``test_estimators.test_monte_carlo_edge_uses_paper_spread_on_negative_s2``
    # uses to trigger a negative s2.
    fixture = Path(__file__).parent.parent / "estimators" / "_fixtures" / "ohlc.csv"
    df = pd.read_csv(fixture).iloc[:10]
    df.columns = [c.capitalize() for c in df.columns]
    assert edge(df.Open, df.High, df.Low, df.Close, sign=True) < 0, (
        "test precondition: this slice produces a negative s2"
    )
    assert monthly_estimates(df)["EDGE"] == 0.0


def test_monthly_estimates_gmm_differs_from_edge_on_hand_example():
    """GMM uses w1 = w2 = 0.5 always; EDGE uses variance-optimal weights.
    They coincide only when the two variances happen to equal; they do
    not on the hand-worked input."""
    est = monthly_estimates(_HAND_DF)
    assert est["EDGE"] != pytest.approx(est["GMM"], abs=1e-12)


# ---------------------------------------------------------------------------
# DGE spread helper
# ---------------------------------------------------------------------------
def test_dge_spread_floors_negative_mean_at_zero():
    """Paper Eq. 26 applied at the DGE monthly level."""
    assert _dge_spread(np.array([-1e-5, -2e-5, -3e-5])) == 0.0


def test_dge_spread_returns_sqrt_of_positive_mean():
    """Mean positive s2 = 4e-4 => spread = 0.02."""
    arr = np.full(3, 4e-4)
    assert _dge_spread(arr) == pytest.approx(0.02, abs=1e-12)


def test_dge_spread_nan_when_all_entries_nan():
    assert np.isnan(_dge_spread(np.array([np.nan, np.nan, np.nan])))


# ---------------------------------------------------------------------------
# Run-shape: tiny-scale end-to-end smoke
# ---------------------------------------------------------------------------
def test_run_figure3_shape_and_counts_on_tiny_grid():
    """With n_trials = 10 the pipeline runs end-to-end and returns the
    correct shape; sd/mean are finite for the frequent-trading design."""
    df = run_figure3(n_trials=10, seed=2024)
    # 16 spreads x 8 estimators = 128 rows.
    assert len(df) == 16 * 8
    assert set(df.columns) == {
        "spread", "estimator", "mean", "sd", "n_valid", "n_trials", "seed"
    }
    assert (df.n_trials == 10).all()
    assert (df.seed == 2024).all()
    # Every cell's n_valid <= n_trials.
    assert (df.n_valid <= df.n_trials).all()
    # Frequent trading (prob = 1) should never leave an estimator undefined,
    # so n_valid should equal n_trials across the whole frame.
    assert (df.n_valid == df.n_trials).all(), (
        df[df.n_valid != df.n_trials][["spread", "estimator", "n_valid"]]
    )
    # mean and sd are finite everywhere.
    assert df[["mean", "sd"]].apply(np.isfinite).all().all()


def test_summarise_output_schema():
    """``summarise`` returns a frame with (Mean, Sd, N_valid) columns, one
    row per estimator in ``FIGURE3_ESTIMATORS`` order."""
    trials = pd.DataFrame(
        {name: np.array([0.01, 0.012, 0.009]) for name in FIGURE3_ESTIMATORS}
    )
    summary = summarise(trials)
    assert list(summary.columns) == ["Mean", "Sd", "N_valid"]
    assert list(summary.index) == list(FIGURE3_ESTIMATORS)
    assert (summary["N_valid"] == 3).all()
    # Mean/Sd are in percent in the summary.
    assert summary.loc["EDGE", "Mean"] == pytest.approx(
        np.mean([0.01, 0.012, 0.009]) * 100
    )


# ---------------------------------------------------------------------------
# Plot wiring
# ---------------------------------------------------------------------------
def test_make_figure_writes_pdf_to_tmp(tmp_path):
    """``make_figure`` writes a non-empty PDF to the supplied path."""
    # Construct a minimal valid results frame.
    rows = []
    for s in FIGURE3_SPREADS:
        for name in FIGURE3_ESTIMATORS:
            rows.append(
                dict(
                    spread=s,
                    estimator=name,
                    mean=s * 100,
                    sd=0.5,
                    n_valid=100,
                    n_trials=100,
                    seed=0,
                )
            )
    df = pd.DataFrame(rows)
    out = tmp_path / "figure3.pdf"
    make_figure(df, out)
    assert out.exists() and out.stat().st_size > 0
