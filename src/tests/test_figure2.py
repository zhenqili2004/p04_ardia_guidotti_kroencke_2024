"""Tests for ``simulations.figure2``.

Figure 2 (Ardia-Guidotti-Kroencke 2024, p. 7) plots the estimated spread
against trading frequency for 4 estimators (EDGE, AR, CS + Roll as an
explicit extra comparison). The paper uses a single-series design: one
estimate per (frequency, estimator) from one whole 210,000-bar series.
Unlike Figure 3 (many months, mean/sd aggregation), there is no per-trial
dispersion to pin here; the tests cover:

- the design grid spans the paper's range (our 12 log-spaced
  trades-per-day points with both endpoints 1 and 390; the count is
  ours, density chosen to match the paper's Figure 2 markers);
  estimator set is exactly EDGE/AR/CS/Roll; fixed 1% true spread;
- the per-series estimator wiring is sane on a small hand-made frame;
- the summary shape is correct; and
- EDGE's convention (paper Eq. 26 zero-floor) is applied through
  ``paper_spread``, confirmed by passing the 10-bar reference slice whose
  signed s2 is negative.
"""

from pathlib import Path

import matplotlib

# A headless backend before pyplot is imported anywhere else in the suite;
# needed when this file runs on its own (e.g. `pytest src/tests/test_figure2.py`)
# on a Windows machine without a display, where Tk is the default.
matplotlib.use("Agg")

import numpy as np  # noqa: E402  (must come after matplotlib.use)
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from estimators import edge  # noqa: E402
from simulations.figure2 import (  # noqa: E402
    ESTIMATOR_CONVENTIONS,
    FIGURE2_ESTIMATORS,
    FIGURE2_PROBS,
    FIGURE2_SPREAD,
    FIGURE2_TRADES_PER_DAY,
    _estimate_series,
    draw_figure2,
    make_figure,
    run_figure2,
)
from simulations.paper_values import TICKS_PER_DAY  # noqa: E402

# Hand-worked 4-bar example re-used from edge_moments docstring, same shape
# ``test_figure3`` uses -- just enough for the estimators to run.
_LOGP_PCT = np.array(
    [[0, 4, -2, 2], [3, 5, -1, 1], [0, 3, -3, -1], [-2, 2, -4, 1]]
)
_O, _H, _L, _C = np.exp(_LOGP_PCT.T / 100)
_HAND_DF = pd.DataFrame({"Open": _O, "High": _H, "Low": _L, "Close": _C})


# ---------------------------------------------------------------------------
# Design pins: grid shape matches the paper and Weijie's PR #13 review
# ---------------------------------------------------------------------------
def test_figure2_trades_per_day_grid_covers_1_to_390():
    """Our 12-point log-spaced grid, both endpoints 1 and 390 inclusive.

    Density is chosen to match the marker density visible in the paper's
    Figure 2 (Ardia et al. 2024, p. 7); the exact count of 12 is ours.
    """
    assert FIGURE2_TRADES_PER_DAY[0] == 1
    assert FIGURE2_TRADES_PER_DAY[-1] == 390
    assert len(FIGURE2_TRADES_PER_DAY) == 12
    # Probability grid is the trades-per-day grid divided by the slot count.
    for tpd, prob in zip(FIGURE2_TRADES_PER_DAY, FIGURE2_PROBS):
        assert prob == pytest.approx(tpd / TICKS_PER_DAY)
    assert FIGURE2_PROBS[-1] == pytest.approx(1.0)


def test_figure2_estimator_set_is_paper_three_plus_roll():
    """Paper plots EDGE, AR and CS; Roll is kept as an explicit extra."""
    assert FIGURE2_ESTIMATORS == ("EDGE", "AR", "CS", "Roll")
    assert len(FIGURE2_ESTIMATORS) == 4


def test_figure2_fixed_true_spread_is_one_percent():
    """Paper's Figure 2 fixes S = 1% and varies only the trading frequency."""
    assert FIGURE2_SPREAD == pytest.approx(0.01)


# ---------------------------------------------------------------------------
# Per-series estimator wiring
# ---------------------------------------------------------------------------
def test_estimate_series_returns_all_four_names():
    est = _estimate_series(_HAND_DF)
    assert set(est.keys()) == set(FIGURE2_ESTIMATORS)


def test_estimate_series_edge_applies_paper_zero_floor():
    """On the 10-bar reference slice EDGE's signed s2 is negative, so
    ``paper_spread(edge(sign=True))`` must be 0 while ``edge(sign=False)``
    returns a positive sqrt(|s2|). Figure 2 reports the former (paper's
    convention), confirming the ``paper_spread`` wiring in _estimate_series.
    """
    fixture = Path(__file__).parent.parent / "estimators" / "_fixtures" / "ohlc.csv"
    df = pd.read_csv(fixture).iloc[:10]
    df.columns = [c.capitalize() for c in df.columns]
    assert edge(df.Open, df.High, df.Low, df.Close, sign=True) < 0, (
        "test precondition: this slice produces a negative s2"
    )
    assert _estimate_series(df)["EDGE"] == 0.0


# ---------------------------------------------------------------------------
# Run-shape: end-to-end smoke
# ---------------------------------------------------------------------------
def test_run_figure2_shape_and_schema_on_small_sample():
    """``run_figure2`` at small n_bars returns 12 x 4 = 48 rows with the
    expected columns; bias_pct is a derived column matching the schema.

    The output persists the sample length, slots/day, probabilities,
    expected trades/day, seed and estimator convention per-row so the
    reader can audit each cell from the CSV alone.
    """
    df = run_figure2(n_bars=100, seed=2024)
    # 12 frequencies x 4 estimators.
    assert len(df) == 12 * 4
    assert set(df.columns) == {
        "prob", "trades_per_day", "slots_per_day", "estimator", "convention",
        "estimate", "true_spread", "bias_pct", "n_bars", "seed",
    }
    assert (df.true_spread == FIGURE2_SPREAD).all()
    assert (df.n_bars == 100).all()
    assert (df.seed == 2024).all()
    assert (df.slots_per_day == TICKS_PER_DAY).all()
    # Convention column matches the per-estimator table and is never blank.
    for name in FIGURE2_ESTIMATORS:
        actual = df[df.estimator == name]["convention"].unique()
        assert list(actual) == [ESTIMATOR_CONVENTIONS[name]]
    # bias_pct = (estimate - FIGURE2_SPREAD) * 100, modulo NaN rows.
    finite = df[np.isfinite(df.estimate)]
    np.testing.assert_allclose(
        finite["bias_pct"],
        (finite["estimate"] - FIGURE2_SPREAD) * 100,
        rtol=0,
        atol=1e-12,
    )


# ---------------------------------------------------------------------------
# Plot wiring
# ---------------------------------------------------------------------------
def test_make_figure_writes_pdf_to_tmp(tmp_path):
    """``make_figure`` writes a non-empty PDF to the supplied path."""
    rows = []
    for tpd, prob in zip(FIGURE2_TRADES_PER_DAY, FIGURE2_PROBS):
        for name in FIGURE2_ESTIMATORS:
            rows.append(
                dict(
                    prob=prob, trades_per_day=tpd, estimator=name,
                    estimate=FIGURE2_SPREAD, true_spread=FIGURE2_SPREAD,
                    bias_pct=0.0, n_bars=100, seed=0,
                )
            )
    df = pd.DataFrame(rows)
    out = tmp_path / "figure2.pdf"
    make_figure(df, out)
    assert out.exists() and out.stat().st_size > 0


def test_draw_figure2_puts_truth_line_and_four_estimator_lines(tmp_path):
    """``draw_figure2`` plots 1 truth line + 4 estimator lines = 5 Line2D objects."""
    import matplotlib.pyplot as plt

    df = run_figure2(n_bars=100, seed=2024)
    fig, ax = plt.subplots()
    draw_figure2(ax, df)
    # 4 estimator lines + 1 truth horizontal line.
    assert len(ax.lines) == 5
    plt.close(fig)
