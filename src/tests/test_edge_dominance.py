r"""Tests for the paper's ordinal claims about EDGE dominance.

The paper's robust qualitative thesis is that EDGE achieves the highest
Pearson / Spearman correlation with the HJ benchmark among all eight
estimators, in Table 3 (full sample), Table 4 Panel B (every time
period) and Table 4 Panel C (every size quintile). Our scope is
narrower on two axes --- see
``src/simulations/paper_values_empirical.py`` for the full discussion:

- **Estimator set** is the four Part B currently writes
  (``TABLE3_AVAILABLE_ESTIMATORS = EDGE, AR, CS, ROLL``), not all eight.
  When Part B adds the DGEs (OHL / CHL / OHLC / CHLO), the claim
  promotes from "argmax over 4" to "argmax over 8" with no edit here
  beyond swapping the tuple.
- **MAPE / RMSE / FNPE are not claimed.** The paper itself notes (p. 10)
  that CS beats EDGE on these in recent periods / large stocks, which
  is exactly our 2003-2021 window.

The four pre-registered ordinal claims this file turns into tests:

1. ``table3_edge_highest_cor_p_among_available`` -- Pearson
2. ``table3_edge_highest_cor_s_among_available`` -- Spearman
3. ``table4_panel_b_edge_highest_in_every_pinned_period``
4. ``table4_panel_c_edge_highest_in_every_quintile``

Skipping
--------
Each test reads the relevant ``_output/crsp_taq/*.csv`` and
``pytest.skip`` s if it is not built. Table 4 Panel B's CSV is not
produced by any committed script yet (see ``test_table4.py``); Panel C
is computed as ``fig5_size_decile_corr_<window>.csv``.
"""

from pathlib import Path

import pandas as pd
import pytest

from settings import config
from simulations.paper_values_empirical import (
    ORDINAL_CLAIMS,
    TABLE3_AVAILABLE_ESTIMATORS,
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
    sub = row.reindex(list(TABLE3_AVAILABLE_ESTIMATORS)).dropna()
    assert not sub.empty, (
        f"row has no values for {list(TABLE3_AVAILABLE_ESTIMATORS)}"
    )
    return str(sub.idxmax())


# ---------------------------------------------------------------------------
# Claim 1 & 2: Table 3 full sample, EDGE highest Pearson / Spearman.
# ---------------------------------------------------------------------------
_TABLE3_CSV = OUT / "table3_paper_window.csv"


def _table3() -> pd.DataFrame:
    df = _skip_if_missing(
        _TABLE3_CSV,
        "run `doit analyze_crsp_taq` (or `python src/analyze_crsp_taq.py`)",
    )
    # Panel has one row per (Estimator, metric). Keep only the four
    # estimators our pipeline produces plus the HJ benchmark row's
    # exclusion; the index is Estimator for cell lookup.
    return df.set_index("Estimator") if "Estimator" in df.columns else df


def _edge_argmax_in_table3(metric_col: str) -> str:
    """Name of the estimator with the highest ``metric_col`` in Table 3."""
    df = _table3()
    assert metric_col in df.columns, (
        f"table3_paper_window.csv is missing column {metric_col!r}; "
        f"got {sorted(df.columns)}"
    )
    sub = df.reindex(list(TABLE3_AVAILABLE_ESTIMATORS))[metric_col].dropna()
    assert not sub.empty, f"no EDGE/AR/CS/ROLL rows in table3 for {metric_col}"
    return str(sub.idxmax())


@pytest.mark.skipif(
    not ORDINAL_CLAIMS["table3_edge_highest_cor_p_among_available"],
    reason="claim disabled in ORDINAL_CLAIMS",
)
def test_table3_edge_highest_pearson_among_available_estimators():
    """``EDGE`` is argmax of Pearson correlation with HJ among EDGE/AR/CS/ROLL."""
    winner = _edge_argmax_in_table3("Cor_P")
    assert winner == "EDGE", (
        f"Highest Pearson correlation with HJ is {winner}, not EDGE "
        f"(scope: {list(TABLE3_AVAILABLE_ESTIMATORS)})"
    )


@pytest.mark.skipif(
    not ORDINAL_CLAIMS["table3_edge_highest_cor_s_among_available"],
    reason="claim disabled in ORDINAL_CLAIMS",
)
def test_table3_edge_highest_spearman_among_available_estimators():
    """``EDGE`` is argmax of Spearman correlation with HJ among EDGE/AR/CS/ROLL."""
    winner = _edge_argmax_in_table3("Cor_S")
    assert winner == "EDGE", (
        f"Highest Spearman correlation with HJ is {winner}, not EDGE "
        f"(scope: {list(TABLE3_AVAILABLE_ESTIMATORS)})"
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
        "needs a period_corr()-style writer in src/analyze_crsp_taq.py "
        "(see test_table4.py for details)",
    ).set_index("period")
    losers = []
    for period in TABLE4_PANEL_B_PIN_PERIODS:
        if period not in df.index:
            pytest.skip(
                f"{_PANEL_B_CSV.name} is missing pinned period {period!r}"
            )
        winner = _argmax_estimator(df.loc[period])
        if winner != "EDGE":
            losers.append((period, winner, float(df.loc[period, winner])))
    assert not losers, (
        f"EDGE is not argmax in every pinned period: {losers} "
        f"(scope: {list(TABLE3_AVAILABLE_ESTIMATORS)})"
    )


# ---------------------------------------------------------------------------
# Claim 4: Table 4 Panel C, EDGE highest in every size quintile.
# ---------------------------------------------------------------------------
# Panel C is written as fig5_size_decile_corr_<window>.csv (decile, not
# quintile, but the ordinal claim is identical: EDGE argmax everywhere).
_FIG5_CSV = OUT / "fig5_size_decile_corr_paper_window.csv"


@pytest.mark.skipif(
    not ORDINAL_CLAIMS["table4_panel_c_edge_highest_in_every_quintile"],
    reason="claim disabled in ORDINAL_CLAIMS",
)
def test_table4_panel_c_edge_highest_in_every_size_bucket():
    """EDGE wins Pearson vs HJ in every size bucket of the Panel C analogue."""
    df = _skip_if_missing(
        _FIG5_CSV,
        "run `doit analyze_crsp_taq` (writes Figure 5 / Table 4 Panel C data)",
    )
    # First column is the size bucket id (decile index). Drop empty frames
    # (post_paper window): then nothing to check.
    if df.empty:
        pytest.skip(f"{_FIG5_CSV.name} is empty")
    df = df.set_index(df.columns[0])
    losers = []
    for bucket in df.index:
        winner = _argmax_estimator(df.loc[bucket])
        if winner != "EDGE":
            losers.append((bucket, winner, float(df.loc[bucket, winner])))
    assert not losers, (
        f"EDGE is not argmax in every size bucket: {losers} "
        f"(scope: {list(TABLE3_AVAILABLE_ESTIMATORS)})"
    )
