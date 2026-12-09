"""Saved-data correlation claims, adapted from PR #33 (cf78e0c).

Use actual Table 3 column names and real Table 4 quintiles, over all eight
estimators. No decile substitution, missing-estimator drop, or missing-row skip.
Only an entirely absent local artifact skips; test_table4_production.py always
checks the reporting pipeline using synthetic data in CI.
"""

from pathlib import Path

import pandas as pd
import pytest

from settings import config
from simulations.paper_values_empirical import (
    ORDINAL_CLAIMS,
    TABLE3_ESTIMATORS,
)

OUT = Path(str(config("OUTPUT_DIR"))) / "crsp_taq"


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------
def _skip_if_missing(path: Path, hint: str) -> pd.DataFrame:
    if not path.exists():
        pytest.skip(f"{path.name} not built; {hint}")
    return pd.read_csv(path)


def _argmax_estimator(row: pd.Series) -> str:
    """Name of the available estimator with the highest value in ``row``."""
    sub = row.reindex(list(TABLE3_ESTIMATORS))
    assert sub.notna().all(), "Missing estimator correlation in Table 4"
    assert not sub.empty, f"row has no values for {list(TABLE3_ESTIMATORS)}"
    return str(sub.idxmax())


# ---------------------------------------------------------------------------
# Claim 1 & 2: Table 3 full sample, EDGE highest Pearson / Spearman.
# ---------------------------------------------------------------------------
_TABLE3_CSV = OUT / "table3_paper_window.csv"


def _table3() -> pd.DataFrame:
    df = _skip_if_missing(
        _TABLE3_CSV,
        "run `doit crsp_taq_report` (or `python src/analyze_crsp_taq.py`)",
    )
    # One row per estimator; HJ is excluded from the ranking.
    return df.set_index("Estimator") if "Estimator" in df.columns else df


def _edge_argmax_in_table3(metric_col: str) -> str:
    """Name of the estimator with the highest ``metric_col`` in Table 3."""
    df = _table3()
    assert metric_col in df.columns, (
        f"table3_paper_window.csv is missing column {metric_col!r}; "
        f"got {sorted(df.columns)}"
    )
    sub = df.reindex(list(TABLE3_ESTIMATORS))[metric_col]
    assert sub.notna().all(), "Missing estimator correlation in Table 3"
    assert not sub.empty, f"no EDGE/AR/CS/ROLL rows in table3 for {metric_col}"
    return str(sub.idxmax())


@pytest.mark.skipif(
    not ORDINAL_CLAIMS["table3_edge_highest_cor_p_among_available"],
    reason="claim disabled in ORDINAL_CLAIMS",
)
def test_table3_edge_highest_pearson_among_available_estimators():
    """EDGE leads Pearson correlation among all eight estimators."""
    winner = _edge_argmax_in_table3("CorP (%)")
    assert winner == "EDGE", (
        f"Highest Pearson correlation with HJ is {winner}, not EDGE "
        f"(scope: {list(TABLE3_ESTIMATORS)})"
    )


@pytest.mark.skipif(
    not ORDINAL_CLAIMS["table3_edge_highest_cor_s_among_available"],
    reason="claim disabled in ORDINAL_CLAIMS",
)
def test_table3_edge_highest_spearman_among_available_estimators():
    """EDGE leads Spearman correlation among all eight estimators."""
    winner = _edge_argmax_in_table3("CorS (%)")
    assert winner == "EDGE", (
        f"Highest Spearman correlation with HJ is {winner}, not EDGE "
        f"(scope: {list(TABLE3_ESTIMATORS)})"
    )


# ---------------------------------------------------------------------------
# Claim 3: Table 4 Panel B, EDGE highest in every pinned period.
# ---------------------------------------------------------------------------
_PANEL_B_CSV = OUT / "table4_panel_b_paper_window.csv"


@pytest.mark.skipif(
    not ORDINAL_CLAIMS["table4_panel_b_edge_highest_in_every_pinned_period"],
    reason="claim disabled in ORDINAL_CLAIMS",
)
def test_table4_panel_b_edge_highest_in_every_pinned_period():
    """EDGE wins Pearson vs HJ in every pinned period (2008-2011, 2012-2015, 2016-2021)."""
    from simulations.paper_values_empirical import (  # noqa: PLC0415
        TABLE4_PANEL_B_PIN_PERIODS,
    )

    df = _skip_if_missing(
        _PANEL_B_CSV,
        "run python -m doit table4",
    ).set_index("period")
    losers = []
    for period in TABLE4_PANEL_B_PIN_PERIODS:
        assert period in df.index, f"Missing pinned period: {period}"
        winner = _argmax_estimator(df.loc[period])
        if winner != "EDGE":
            losers.append((period, winner, float(df.loc[period, winner])))
    assert not losers, (
        f"EDGE is not argmax in every pinned period: {losers} "
        f"(scope: {list(TABLE3_ESTIMATORS)})"
    )


# ---------------------------------------------------------------------------
# Claim 4: Table 4 Panel C, EDGE highest in every size quintile.
# ---------------------------------------------------------------------------
_PANEL_C_CSV = OUT / "table4_panel_c_paper_window.csv"


@pytest.mark.skipif(
    not ORDINAL_CLAIMS["table4_panel_c_edge_highest_in_every_quintile"],
    reason="claim disabled in ORDINAL_CLAIMS",
)
def test_table4_panel_c_edge_highest_in_every_size_bucket():
    """EDGE wins Pearson vs HJ in every actual Table 4 size quintile."""
    df = _skip_if_missing(
        _PANEL_C_CSV,
        "run python -m doit table4",
    )
    assert set(df.size_quintile) == {1, 2, 3, 4, 5}
    df = df.set_index("size_quintile")
    losers = []
    for bucket in df.index:
        winner = _argmax_estimator(df.loc[bucket])
        if winner != "EDGE":
            losers.append((bucket, winner, float(df.loc[bucket, winner])))
    assert not losers, (
        f"EDGE is not argmax in every size bucket: {losers} "
        f"(scope: {list(TABLE3_ESTIMATORS)})"
    )
