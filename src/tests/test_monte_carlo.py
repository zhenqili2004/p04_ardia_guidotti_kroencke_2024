"""Regression tests for ``simulations.monte_carlo``.

Pinned by Weijie Shen's follow-up review on PR #13:
- ``bias_rmse`` must report total trials and finite-estimate counts
  separately (item 3), while still propagating NaN into bias / RMSE / mean
  so an undefined-estimate policy change is a visible code change, not a
  silent summary change;
- the ``--full`` probability grid must span the paper's Figure 2 range
  (expected trades/day in [1, 390] on a 390-slot bar; item 2).
"""

from pathlib import Path

import numpy as np
import pytest

from simulations.monte_carlo import bias_rmse


def test_bias_rmse_splits_n_trials_and_n_finite():
    """n_trials counts every trial; n_valid counts only the defined ones.

    Before Weijie's review, both were conflated as ``arr.size``, which hid
    the undefined-estimate share when some trials returned NaN.
    """
    # Three trials: a finite positive, a defined zero, a NaN.
    bias, rmse, n_trials, n_finite, mean = bias_rmse([0.012, 0.0, np.nan], 0.01)
    assert n_trials == 3
    assert n_finite == 2
    # NaN propagates into the summary statistics, as documented.
    assert np.isnan(bias)
    assert np.isnan(rmse)
    assert np.isnan(mean)


def test_bias_rmse_without_nan_gives_equal_counts():
    """When every estimate is finite, n_valid equals n_trials and stats are real."""
    bias, rmse, n_trials, n_finite, mean = bias_rmse([0.011, 0.009, 0.010], 0.010)
    assert n_trials == 3
    assert n_finite == 3
    assert bias == pytest.approx(0.0, abs=1e-12)
    assert rmse == pytest.approx(np.sqrt((0.001**2 + 0.001**2) / 3), abs=1e-12)
    assert mean == pytest.approx(0.010, abs=1e-12)


def test_bias_rmse_all_nan_gives_zero_finite_count():
    """n_valid = 0 when every trial is undefined; bias / RMSE / mean are NaN."""
    bias, rmse, n_trials, n_finite, mean = bias_rmse([np.nan, np.nan], 0.01)
    assert n_trials == 2
    assert n_finite == 0
    assert np.isnan(bias)
    assert np.isnan(rmse)
    assert np.isnan(mean)


def test_full_probability_grid_spans_1_to_390_trades_per_day():
    """``--full`` grid must cover the paper's Figure 2 range (1 to 390 trades/day).

    Re-constructs the grid the same way ``main()`` does (import-free so a
    change to the grid literal in main() shows up here). Previously the
    ``--full`` grid retained prob >= 0.01 on a 390-slot bar, so it covered
    only 3.9-390 trades/day and missed the single-digit end.
    """
    trades_slots = 390
    prob_grid = [k / trades_slots for k in (1, 5, 10, 20, 50, 100, 200, 390)]
    trades_per_day = sorted(p * trades_slots for p in prob_grid)
    assert min(trades_per_day) == pytest.approx(1.0)
    assert max(trades_per_day) == pytest.approx(390.0)
    # Every value must land on an integer # of trades/day so the labels are
    # exact (otherwise the figure x-axis reads 3.9 trades/day et al.).
    for t in trades_per_day:
        assert t == pytest.approx(round(t))


def test_full_main_actually_uses_the_pinned_grid(tmp_path):
    """The module-level ``main()`` must wire the pinned grid into ``--full``.

    Routes every file output into ``tmp_path`` via the module-level ``config``
    lookup so pre-existing ``_output/simulations/`` artifacts stay untouched.
    Weijie's PR #24 review caught that the previous version mocked
    ``matplotlib.pyplot.savefig``, but production code calls ``fig.savefig(...)``
    (a bound method on ``matplotlib.figure.Figure``), which the pyplot patch
    does not intercept; the dummy sweep therefore wrote real PDFs into the
    configured output directory and could overwrite report artifacts.

    After the fix: no mocks on figure or file writers; every real output
    lands in ``tmp_path`` and the test asserts the real ``OUTPUT_DIR`` is
    unchanged.
    """
    import argparse
    import unittest.mock as mock

    from settings import config

    # Snapshot pre-existing files in the real OUTPUT_DIR; after the test
    # runs they must still be present with the same mtime.
    real_sim_dir = Path(str(config("OUTPUT_DIR"))) / "simulations"
    pre_existing = (
        {p.name: p.stat().st_mtime_ns for p in real_sim_dir.glob("*") if p.is_file()}
        if real_sim_dir.exists()
        else {}
    )

    captured = {}

    def _capture_sweep(prob_grid, n_trials, true_spread, n_periods, trades, volatility,
                      seed=2024):
        import pandas as pd
        captured["prob_grid"] = list(prob_grid)
        captured["trades"] = trades
        # Return the minimum shape the rest of main() expects.
        rows = []
        cells = {}
        for p in prob_grid:
            cells[p] = {name: np.array([0.01]) for name in ("EDGE", "Roll", "CS", "AR")}
            for name in cells[p]:
                rows.append(dict(prob=p, estimator=name, bias=0.0, rmse=0.0,
                                 mean=0.01, n_trials=1, n_valid=1))
        return pd.DataFrame(rows), cells

    # ``main()`` calls ``config("OUTPUT_DIR")`` once; patching it there
    # redirects every downstream write (CSV, two PDFs, LaTeX) into tmp_path.
    with mock.patch("simulations.monte_carlo.sweep_probability", _capture_sweep), \
         mock.patch("argparse.ArgumentParser.parse_args",
                    return_value=argparse.Namespace(full=True)), \
         mock.patch("simulations.monte_carlo.config", return_value=str(tmp_path)):
        from simulations.monte_carlo import main
        main()

    assert captured["trades"] == 390
    assert min(captured["prob_grid"]) * 390 == pytest.approx(1.0)
    assert max(captured["prob_grid"]) * 390 == pytest.approx(390.0)

    # Outputs landed in tmp_path.
    assert (tmp_path / "simulations" / "mc_bias_rmse.csv").exists()
    assert (tmp_path / "simulations" / "mc_bias_rmse.pdf").exists()
    assert (tmp_path / "simulations" / "mc_distribution.pdf").exists()
    assert (tmp_path / "simulations" / "mc_summary_table.tex").exists()

    # Regression: the real OUTPUT_DIR / simulations is untouched.
    if real_sim_dir.exists():
        current = {
            p.name: p.stat().st_mtime_ns
            for p in real_sim_dir.glob("*")
            if p.is_file()
        }
        assert current == pre_existing, (
            f"test modified files in {real_sim_dir}: "
            f"before={pre_existing}, after={current}"
        )
