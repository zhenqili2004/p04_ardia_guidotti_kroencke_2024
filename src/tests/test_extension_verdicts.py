"""
Tests for `extension.verdicts`: the scoring rules, and the verdict file the
pipeline writes.

The scoring rules are tested on small hand-made summaries. The verdict file
(`_output/extension/criteria_verdicts.parquet`, written by `doit`) is
checked for shape and for agreement with `extension.criteria`; those tests
skip when the file has not been built (as in CI).

No test asserts that every criterion passes. A criterion that is not met
is a result to report, and must not break `doit` or the test suite.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from extension import criteria
from extension import experiments as ex
from extension import verdicts as vd
from settings import config

VERDICTS_PATH = Path(str(config("OUTPUT_DIR"))) / "extension" / vd.VERDICTS_FILE


# ---------------------------------------------------------------------------
# Scoring rules on hand-made summaries
# ---------------------------------------------------------------------------
def _summary(**design) -> pd.DataFrame:
    """EDGE and rho_hat rows of one cell in the applicable region."""
    base = {
        **ex.BASE_DESIGN,
        "experiment": "e1",
        "cell": 0,
        "volatility": 0.01 / 0.67,
        "trades_per_bar_expected": 390.0,
        "prediction": "order_splitting",
        "n_trials": 400,
        "n_valid": 400,
        "estimator": "EDGE",
        "mean_s2": 1.0e-4,
        "se_s2": 1.0e-6,
        "mean_predicted_s2": 1.0e-4,
        "median_bias": 0.0,
        "sd": 0.05,
        "coverage": 0.95,
    }
    base.update(design)
    edge_row = {**base, "estimator": "EDGE"}
    rho_row = {**base, "estimator": "rho_hat"}
    return pd.DataFrame([edge_row, rho_row])


def _verdict(summary: pd.DataFrame, criterion: str) -> pd.DataFrame:
    v = vd.score_summaries(summary)
    return v[v.criterion == criterion]


def test_a_cell_in_the_applicable_region_gets_all_three_criteria():
    v = vd.score_summaries(_summary())
    assert list(v.criterion) == [
        "prediction_order_splitting",
        "rho_hat_median_bias",
        "rho_hat_coverage",
    ]
    assert v.passed.all()


@pytest.mark.parametrize(
    "median_bias, passed",
    [(0.05, True), (-0.05, True), (0.0501, False), (-0.0501, False), (np.nan, False)],
)
def test_median_bias_bound_is_inclusive_and_two_sided(median_bias, passed):
    v = _verdict(_summary(median_bias=median_bias), "rho_hat_median_bias")
    assert v.passed.item() is passed


@pytest.mark.parametrize(
    "coverage, passed", [(0.90, True), (0.98, True), (0.8975, False), (0.9825, False)]
)
def test_coverage_band_is_inclusive(coverage, passed):
    assert (
        _verdict(_summary(coverage=coverage), "rho_hat_coverage").passed.item()
        is passed
    )


@pytest.mark.parametrize(
    # Just inside and just outside 10%; exactly 10% is not representable in binary.
    "mean_s2, passed",
    [(1.099e-4, True), (0.901e-4, True), (1.101e-4, False), (0.899e-4, False)],
)
def test_prediction_relative_error_bound(mean_s2, passed):
    v = _verdict(_summary(mean_s2=mean_s2), "prediction_order_splitting")
    assert v.value.item() == pytest.approx(abs(mean_s2 / 1.0e-4 - 1))
    assert v.passed.item() is passed


@pytest.mark.parametrize(
    "design",
    [
        {"trades_per_bar_expected": 19.5},  # 390 slots x prob 0.05
        {"n_bars": 1000},
        {"spread_to_volatility": 0.33},
        {"auction_open": True, "prediction": None},
        {"tick": 0.001, "prediction": None},
        {"alpha": 0.5, "rho": 0.0, "prediction": "price_impact"},
    ],
)
def test_cells_outside_the_applicable_region_get_no_rho_hat_verdict(design):
    v = vd.score_summaries(_summary(**design))
    assert not v.criterion.str.startswith("rho_hat").any()


def test_prediction_is_checked_outside_the_rho_hat_region_but_inside_its_own():
    # spread / volatility = 0.33 is outside APPLICABLE_REGION but inside
    # PREDICTION_CHECK_REGION, which has no spread-to-volatility condition.
    v = vd.score_summaries(_summary(spread_to_volatility=0.33))
    assert list(v.criterion) == ["prediction_order_splitting"]
    # Thin trading is outside both.
    assert vd.score_summaries(_summary(trades_per_bar_expected=19.5)).empty


def test_designs_without_a_prediction_get_no_prediction_verdict():
    v = vd.score_summaries(_summary(prediction=None))
    assert not v.criterion.str.startswith("prediction").any()


def test_price_impact_prediction_uses_its_own_priority():
    v = vd.score_summaries(_summary(alpha=0.5, rho=0.0, prediction="price_impact"))
    assert v.criterion.tolist() == ["prediction_price_impact"]
    assert v.priority.item() == criteria.PREDICTIONS["price_impact"]["priority"]


def test_the_papers_21_bar_design_gets_no_verdict():
    """e1p is descriptive: not loaded for scoring, and outside both regions."""
    assert "e1p" not in ex.SCORED_EXPERIMENTS
    paper = _summary(experiment="e1p", n_bars=21, spread_to_volatility=1 / 3)
    assert vd.score_summaries(paper).empty


def test_unknown_region_condition_is_an_error():
    with pytest.raises(KeyError):
        vd.in_region(_summary().iloc[0], {"min_spread": 0.01})


def test_edge_matches_bidask_on_the_reference_data():
    pytest.importorskip("bidask")
    assert vd.edge_vs_bidask_max_abs_diff() <= criteria.EDGE_VS_BIDASK_ABS_TOL


# ---------------------------------------------------------------------------
# The verdict file written by the pipeline (skipped when absent)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def verdicts():
    if not VERDICTS_PATH.exists():
        pytest.skip(f"{VERDICTS_PATH.name} not built; run `doit extension_verdicts`")
    return pd.read_parquet(VERDICTS_PATH)


EXPECTED_THRESHOLDS = {
    "edge_vs_bidask": (np.nan, criteria.EDGE_VS_BIDASK_ABS_TOL),
    "prediction_order_splitting": (np.nan, criteria.PREDICTION_MAX_REL_ERROR_S2),
    "prediction_price_impact": (np.nan, criteria.PREDICTION_MAX_REL_ERROR_S2),
    "prediction_open_auction": (np.nan, criteria.PREDICTION_MAX_REL_ERROR_S2),
    "rho_hat_median_bias": (np.nan, criteria.RHO_HAT_MAX_ABS_MEDIAN_BIAS),
    "rho_hat_coverage": criteria.RHO_HAT_COVERAGE_RANGE,
}


def test_verdict_file_is_well_formed(verdicts):
    assert list(verdicts.columns) == vd.VERDICT_COLUMNS
    assert verdicts.passed.dtype == bool
    assert set(verdicts.criterion) <= set(EXPECTED_THRESHOLDS)
    assert (verdicts.criterion == "edge_vs_bidask").sum() == 1
    assert set(verdicts.experiment) <= {"reference", *ex.SCORED_EXPERIMENTS}
    rows = verdicts[verdicts.criterion != "edge_vs_bidask"]
    assert not rows.duplicated(["criterion", "experiment", "cell"]).any()
    # The P1 criteria are scored somewhere, or the experiments were not run.
    assert {
        "rho_hat_median_bias",
        "rho_hat_coverage",
        "prediction_order_splitting",
    } <= set(verdicts.criterion)


def test_verdict_thresholds_are_the_pre_registered_ones(verdicts):
    for criterion, (low, high) in EXPECTED_THRESHOLDS.items():
        rows = verdicts[verdicts.criterion == criterion]
        if rows.empty:
            continue
        np.testing.assert_array_equal(rows.threshold_low, low, err_msg=criterion)
        np.testing.assert_array_equal(rows.threshold_high, high, err_msg=criterion)


def test_verdict_pass_flags_follow_from_values_and_thresholds(verdicts):
    for row in verdicts.itertuples():
        expected = vd._passed(row.value, row.threshold_low, row.threshold_high)
        assert row.passed == expected, (row.criterion, row.experiment, row.cell)


def test_verdict_file_agrees_with_the_current_summaries(verdicts):
    """Rescoring the summaries on disk reproduces every experiment verdict."""
    out_dir = VERDICTS_PATH.parent
    if not all(
        ex.output_paths(name, out_dir)[0].exists() for name in ex.SCORED_EXPERIMENTS
    ):
        pytest.skip("experiment summaries not built")
    rescored = vd.score_summaries(vd.load_summaries(out_dir)).reset_index(drop=True)
    stored = verdicts[verdicts.criterion != "edge_vs_bidask"].reset_index(drop=True)
    pd.testing.assert_frame_equal(
        stored[rescored.columns], rescored, check_dtype=False, check_exact=False
    )
