"""
Tests for `extension.experiments`: the grids, seeding, the paper's estimator
conventions and the summary statistics.

The experiments themselves run in `doit` (minutes); these tests use a few
trials of small designs, so they run in seconds and need no `_output/`.
"""

from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest

from estimators import corwin_schultz, edge, edge_moments, roll
from extension import criteria
from extension import experiments as ex
from extension.diagnostics import edge_diagnostics
from simulations import simulate_ohlc_violations

FIXTURES = Path(__file__).parent.parent / "estimators" / "_fixtures"

# A small design that runs in milliseconds: 300 bars x 20 trades.
SMALL = {
    **ex.BASE_DESIGN,
    "experiment": "e1",
    "cell": 0,
    "n_bars": 300,
    "trades": 20,
    "rho": 0.5,
    "volatility": 0.01 / 0.67,
    "trades_per_bar_expected": 20.0,
    "prediction": "order_splitting",
}
SMALL = {col: SMALL[col] for col in ex.DESIGN_COLUMNS}


# ---------------------------------------------------------------------------
# Grids
# ---------------------------------------------------------------------------
def test_e1_grid_varies_trades_with_every_slot_trading():
    """P1's main result varies trades per bar with prob = 1 (README item 1)."""
    cells = ex.experiment_cells("e1")
    assert {c["prob"] for c in cells} == {1.0}
    assert sorted({c["rho"] for c in cells}) == [round(0.1 * k, 1) for k in range(9)]
    assert sorted({c["trades"] for c in cells}) == [2, 5, 10, 20, 50, 100, 390]
    assert len(cells) == 9 * 7


def test_e1b_grid_thins_by_prob_only():
    """Thinning by empty minutes is a separate experiment, at 390 slots per bar."""
    cells = ex.experiment_cells("e1b")
    assert all(c["prob"] < 1 and c["trades"] == 390 for c in cells)
    with_rho = [c for c in cells if c["rho"] > 0]
    assert {c["persistence"] for c in with_rho} == {"time", "trade"}


def test_e1p_is_the_papers_design_with_e1s_grid():
    """21 daily bars, daily volatility 3%, S = 1% and 3%; descriptive only."""
    cells = ex.experiment_cells("e1p")
    assert {c["n_bars"] for c in cells} == {21}
    assert {c["volatility"] for c in cells} == {0.03}
    assert {c["prob"] for c in cells} == {1.0}
    assert sorted({c["spread"] for c in cells}) == [0.01, 0.03]
    assert sorted({round(c["spread_to_volatility"], 4) for c in cells}) == [0.3333, 1.0]
    e1 = ex.experiment_cells("e1")
    for key in ("rho", "trades"):
        assert {c[key] for c in cells} == {c[key] for c in e1}
    assert len(cells) == 2 * len(e1)
    assert "e1p" not in ex.SCORED_EXPERIMENTS
    assert ex.SCORED_EXPERIMENTS == ["e1", "e1b", "e6"]


def test_cells_are_indexed_in_order_and_volatility_matches_ratio():
    for name in ex.EXPERIMENTS:
        cells = ex.experiment_cells(name)
        assert [c["cell"] for c in cells] == list(range(len(cells)))
        for c in cells:
            assert c["experiment"] == name
            assert c["spread"] / c["volatility"] == pytest.approx(
                c["spread_to_volatility"]
            )
            assert c["trades_per_bar_expected"] == c["trades"] * c["prob"]
            # P1 designs: no impact, auctions or tick, so order splitting applies.
            assert c["prediction"] == "order_splitting"


def test_seed_ids_are_unique_and_cover_every_experiment():
    assert set(ex.EXPERIMENT_SEED_IDS) == set(ex.EXPERIMENTS)
    assert len(set(ex.EXPERIMENT_SEED_IDS.values())) == len(ex.EXPERIMENT_SEED_IDS)


# ---------------------------------------------------------------------------
# Seeds and reproducibility
# ---------------------------------------------------------------------------
def test_trial_rng_depends_on_experiment_cell_and_trial_only():
    def draw(*key):
        return ex.trial_rng(*key).random(3)

    np.testing.assert_array_equal(draw("e1", 3, 7), draw("e1", 3, 7))
    for other in [("e1", 3, 8), ("e1", 4, 7), ("e6", 3, 7)]:
        assert not np.array_equal(draw("e1", 3, 7), draw(*other)), other


def test_results_do_not_depend_on_chunking_or_cell_order():
    other = {**SMALL, "cell": 1, "rho": 0.0}
    a = ex.run_trials([SMALL, other], n_trials=5, chunk=5)
    b = ex.run_trials([other, SMALL], n_trials=5, chunk=2)
    pd.testing.assert_frame_equal(a, b)


def test_results_do_not_depend_on_worker_processes():
    serial = ex.run_trials([SMALL], n_trials=4, workers=1, chunk=1)
    parallel = ex.run_trials([SMALL], n_trials=4, workers=2, chunk=1)
    pd.testing.assert_frame_equal(serial, parallel)


def test_summary_survives_a_parquet_round_trip(tmp_path):
    summary = ex.summarize(ex.run_trials([SMALL], n_trials=3))
    path = tmp_path / "summary.parquet"
    summary.to_parquet(path, index=False)
    pd.testing.assert_frame_equal(pd.read_parquet(path), summary)


# ---------------------------------------------------------------------------
# Estimator conventions (paper's Table 2)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def noisy_bars():
    """Spread small relative to volatility: many negative CS windows."""
    return simulate_ohlc_violations(
        n=250, trades=50, spread=0.005, volatility=0.03, rng=np.random.default_rng(11)
    )


def test_edge_and_dges_reset_to_zero_only_at_the_final_estimate(noisy_bars):
    b = noisy_bars
    est, diag = ex.estimate_spreads(b.Open, b.High, b.Low, b.Close)
    assert est["EDGE"] == (np.sqrt(max(diag.s2, 0.0)), diag.s2 <= 0)
    m = edge_moments(b.Open, b.High, b.Low, b.Close)
    for name, terms in [
        ("OHL", m.ohl),
        ("OHLC", m.ohlc),
        ("CHL", m.chl),
        ("CHLO", m.chlo),
    ]:
        mean = np.nanmean(terms)
        assert est[name][0] == pytest.approx(np.sqrt(max(mean, 0.0)), rel=1e-12), name
        assert est[name][1] == (mean <= 0), name


@pytest.mark.filterwarnings(r"ignore:mean\(x1\).*is not positive:RuntimeWarning")
def test_negative_edge_is_zero_and_counted_as_non_positive():
    """On 10 reference bars S_hat^2 < 0: EDGE is 0, not bidask's sqrt(|S_hat^2|)."""
    data = pd.read_csv(FIXTURES / "ohlc.csv").iloc[:10]
    est, diag = ex.estimate_spreads(data.Open, data.High, data.Low, data.Close)
    assert diag.s2 < 0
    assert est["EDGE"] == (0.0, True)
    assert edge(data.Open, data.High, data.Low, data.Close) > 0  # bidask's convention


def test_cs_averages_two_day_estimates_before_the_reset(noisy_bars):
    b = noisy_bars
    est, _ = ex.estimate_spreads(b.Open, b.High, b.Low, b.Close)
    raw = corwin_schultz(
        b.Open, b.High, b.Low, b.Close, overnight_adjust=True, clip_negative=False
    )
    window_clipped = corwin_schultz(
        b.Open, b.High, b.Low, b.Close, overnight_adjust=True, clip_negative=True
    )
    assert est["CS"] == (max(raw, 0.0), raw <= 0)
    # Clipping each window first (the module default before #13) would bias CS up.
    assert est["CS"][0] < window_clipped


@pytest.mark.filterwarnings(r"ignore:mean\(x1\).*is not positive:RuntimeWarning")
def test_roll_is_zero_when_the_serial_covariance_is_not_negative():
    # Accelerating prices: returns rise steadily, so their serial covariance > 0.
    close = np.exp(np.cumsum(np.linspace(0.001, 0.01, 40)))
    r = roll(close, close, close, close)
    assert np.isnan(r) or r == 0.0  # NaN before #13, 0.0 after it
    est, _ = ex.estimate_spreads(close, close * 1.001, close * 0.999, close)
    assert est["Roll"] == (0.0, True)


@pytest.mark.filterwarnings(r"ignore:mean\(x1\).*is not positive:RuntimeWarning")
@pytest.mark.parametrize(
    "reported, expected",
    [(np.nan, (0.0, True)), (0.0, (0.0, True)), (0.02, (0.02, False))],
)
def test_roll_flag_holds_under_both_conventions(monkeypatch, reported, expected):
    """roll() reports a non-negative covariance as NaN (before #13) or 0 (after)."""
    monkeypatch.setattr(ex, "roll", lambda *prices: reported)
    close = np.exp(np.cumsum(np.linspace(0.001, 0.01, 40)))
    est, _ = ex.estimate_spreads(close, close * 1.001, close * 0.999, close)
    assert est["Roll"] == expected


def test_spread_x1_matches_the_diagnostics(noisy_bars):
    b = noisy_bars
    est, _ = ex.estimate_spreads(b.Open, b.High, b.Low, b.Close)
    d = edge_diagnostics(b.Open, b.High, b.Low, b.Close)
    assert est["spread_x1"][0] == d.spread_x1


# ---------------------------------------------------------------------------
# Summary statistics, on a hand-made per-trial table
# ---------------------------------------------------------------------------
def _hand_trials() -> pd.DataFrame:
    """Four trials of one cell, with values chosen to check by hand."""
    rows = []
    edge_values = [0.010, 0.012, 0.0, np.nan]
    edge_nonpos = [False, False, True, False]
    rho_values = [0.4, 0.5, 0.6, np.nan]
    z_values = [3.0, 1.0, -2.5, np.nan]
    for i in range(4):
        row = {**SMALL, "trial": i}
        row.update(
            rho_b_realized=0.5,
            rho_b_expected=0.46,
            boundary_gap_mean=1.0,
            effective_spread=0.011,
            effective_spread_open_close=0.010,
            trades_per_bar=20.0,
            s2=[1.0e-4, 1.44e-4, -1.0e-5, np.nan][i],
            w2=0.5,
            predicted_s2=[0.75e-4, 0.75e-4, 0.75e-4, np.nan][i],
            rho_hat=rho_values[i],
            rho_hat_se=0.05,
            # Intervals: trial 0 misses 0.5 (0.30-0.48), trials 1-2 cover it;
            # all three cover rho_b_expected = 0.46.
            rho_hat_ci_low=[0.30, 0.40, 0.45, np.nan][i],
            rho_hat_ci_high=[0.48, 0.60, 0.75, np.nan][i],
            z_overid=z_values[i],
            reliable=[True, True, False, False][i],
        )
        for name in ex.SPREAD_ESTIMATORS:
            row[name] = edge_values[i]
            row[f"{name}_nonpositive"] = edge_nonpos[i]
        rows.append(row)
    return pd.DataFrame(rows, columns=ex.trial_columns())


def test_summary_of_spread_estimates_by_hand():
    s = ex.summarize(_hand_trials())
    e = s[s.estimator == "EDGE"].iloc[0]
    # Defined estimates: 0.010, 0.012, 0.0 (the NaN trial is dropped).
    assert e.n_valid == 3
    assert e["mean"] == pytest.approx(0.022 / 3)
    assert e["median"] == pytest.approx(0.010)
    # sd across trials of the defined estimates (n - 1 in the denominator).
    assert e.sd == pytest.approx(
        np.sqrt(
            (0.010 - 0.022 / 3) ** 2 + (0.012 - 0.022 / 3) ** 2 + (0.0 - 0.022 / 3) ** 2
        )
        / np.sqrt(2)
    )
    assert e.bias_open_close == pytest.approx((0.0 + 0.002 - 0.010) / 3)
    assert e.rmse_open_close == pytest.approx(np.sqrt((0.0 + 0.002**2 + 0.010**2) / 3))
    assert e.bias_all == pytest.approx((-0.001 + 0.001 - 0.011) / 3)
    assert e.fnpe == pytest.approx(1 / 3)
    assert e.mean_s2 == pytest.approx((1.0e-4 + 1.44e-4 - 1.0e-5) / 3)
    assert e.mean_predicted_s2 == pytest.approx(0.75e-4)
    assert e.n_trials == 4


def test_summary_of_rho_hat_by_hand():
    s = ex.summarize(_hand_trials())
    r = s[s.estimator == "rho_hat"].iloc[0]
    assert r.n_valid == 3
    assert r["median"] == pytest.approx(0.5)  # median of (0.4, 0.5, 0.6)
    assert r.median_bias == pytest.approx(0.0)  # median of (-0.1, 0, 0.1)
    assert r.sd == pytest.approx(0.1)
    # Covered in trials 1 and 2; the NaN trial counts as not covered.
    assert r.coverage == pytest.approx(2 / 4)
    # |z| > 1.96 in trials 0 and 2.
    assert r.reject_rate == pytest.approx(2 / 4)
    assert r.reliable_rate == pytest.approx(2 / 4)
    assert r.mean_se == pytest.approx(0.05)
    # Supplementary: coverage of rho_b_expected = 0.46, in trials 0-2.
    assert r.coverage_expected == pytest.approx(3 / 4)


def test_summary_has_one_row_per_cell_and_estimator():
    s = ex.summarize(ex.run_trials([SMALL, {**SMALL, "cell": 1}], n_trials=2))
    assert list(s.columns) == ex.SUMMARY_COLUMNS
    assert len(s) == 2 * (len(ex.SPREAD_ESTIMATORS) + 1)
    assert not s.duplicated(["cell", "estimator"]).any()


def test_rho_hat_interval_uses_the_pre_registered_level():
    trials = ex.run_trials([SMALL], n_trials=1)
    t = trials.iloc[0]
    half_width = (t.rho_hat_ci_high - t.rho_hat_ci_low) / 2
    z = half_width / t.rho_hat_se
    assert z == pytest.approx(NormalDist().inv_cdf(0.5 + criteria.RHO_HAT_CI_LEVEL / 2))
