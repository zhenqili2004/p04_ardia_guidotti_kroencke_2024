r"""Tests for Table 4 Panel B against the pre-registered paper values.

Table 4 of Ardia-Guidotti-Kroencke (2024, JFE p. 12) reports the Pearson
correlation between each spread estimator and the HJ benchmark, broken
out by time period (Panel B) and by size quintile (Panel C). The paper
values, tolerances and expected failures are pre-registered in
``src/simulations/paper_values_empirical.py`` (committed on 2026-12-04
as PR #21, before any Part C numbers were seen).

What this file checks
---------------------
- **Panel B pinned sub-periods** (``2008-2011``, ``2012-2015``,
  ``2016-2021``): each of our EDGE / AR / CS / ROLL cells is within
  ``TABLE4_PANEL_B_PEARSON_ABS_TOL = 3.0`` percentage points of the
  paper's value. The three ROLL cells are listed in
  ``TABLE4_PANEL_B_EXPECTED_FAILURES`` with a documented reason and
  marked ``xfail(strict=False)`` so a regression elsewhere fails
  loudly while the known gap stays visible.
- **Non-pinned periods** (``1993-1996``, ``1997-2000``, ``2001-2002``,
  ``2003-2007``): straddle the Monthly-TAQ-only era our WRDS
  subscription does not cover, so they are not numerically compared.
  The paper reference values are kept in the pre-reg dict for context.
- **Panel C** (size quintiles): size quintiles are sorted over the
  full 1993-2021 sample, so our 2003-2021 window has different cutoffs
  and the numerical values are not pinned. ``test_edge_dominance.py``
  covers the ordinal "EDGE highest in every quintile" claim.

Skipping
--------
This file reads ``_output/crsp_taq/table4_panel_b_<window>.csv``, which
is written by a ``period_corr()`` function that the pre-registration
file (``paper_values_empirical.py`` docstring) names as "test_table4
scope" but which no PR has landed yet. Until the production code
commits and writes the CSV, every test here skips with a message
pointing at that gap. When the CSV lands the tests activate without
any edit here.
"""

from pathlib import Path

import pandas as pd
import pytest

from settings import config
from simulations.paper_values_empirical import (
    TABLE3_AVAILABLE_ESTIMATORS,
    TABLE3_ESTIMATORS,
    TABLE4_PANEL_B,
    TABLE4_PANEL_B_EXPECTED_FAILURES,
    TABLE4_PANEL_B_PEARSON_ABS_TOL,
    TABLE4_PANEL_B_PIN_PERIODS,
)

OUT = Path(str(config("OUTPUT_DIR"))) / "crsp_taq"
_PANEL_B_CSV = OUT / "table4_panel_b_paper_window.csv"


def _panel_b() -> pd.DataFrame:
    """Return Table 4 Panel B as a DataFrame indexed by period.

    Expected schema: one row per period, columns named after the
    estimators in ``TABLE3_AVAILABLE_ESTIMATORS``, values in **percent**
    (so they match the pre-registered ``TABLE4_PANEL_B`` tuples).
    """
    if not _PANEL_B_CSV.exists():
        pytest.skip(
            f"{_PANEL_B_CSV.name} not built; needs a period_corr()-style "
            f"writer in src/analyze_crsp_taq.py. The pre-registration file "
            f"(src/simulations/paper_values_empirical.py) names the "
            f"'test_table4 scope' these tests fill. Add the writer and "
            f"these tests activate without further edits."
        )
    df = pd.read_csv(_PANEL_B_CSV)
    assert "period" in df.columns, (
        f"{_PANEL_B_CSV.name} is missing a 'period' column"
    )
    return df.set_index("period")


def _paper_cell(period: str, estimator: str) -> float:
    """Pearson correlation the paper reports for ``(period, estimator)``.

    Looks up ``TABLE4_PANEL_B[period]``, which is a tuple in
    ``TABLE3_ESTIMATORS`` order, and picks the column that matches
    ``estimator``.
    """
    idx = TABLE3_ESTIMATORS.index(estimator)
    return float(TABLE4_PANEL_B[period][idx])


# ---------------------------------------------------------------------------
# One parametrised test per (pinned period, available estimator) cell.
# ---------------------------------------------------------------------------
# The xfail decorator is attached per-cell via the parametrize id so a
# future rerun that silently fixes the ROLL gap shows up as XPASS.
def _xfail_marks(period: str, estimator: str):
    reason = TABLE4_PANEL_B_EXPECTED_FAILURES.get((period, estimator))
    if reason is None:
        return []
    return [pytest.mark.xfail(reason=reason, strict=False)]


@pytest.mark.parametrize(
    ("period", "estimator"),
    [
        pytest.param(p, e, marks=_xfail_marks(p, e), id=f"{p}:{e}")
        for p in TABLE4_PANEL_B_PIN_PERIODS
        for e in TABLE3_AVAILABLE_ESTIMATORS
    ],
)
def test_table4_panel_b_cell_within_tolerance(period: str, estimator: str):
    """``|ours - paper| <= TABLE4_PANEL_B_PEARSON_ABS_TOL`` in each pinned cell."""
    ours_row = _panel_b().loc[period]
    assert estimator in ours_row.index, (
        f"{_PANEL_B_CSV.name} is missing column {estimator!r}; "
        f"expected one of {list(TABLE3_AVAILABLE_ESTIMATORS)}"
    )
    ours = float(ours_row[estimator])
    paper = _paper_cell(period, estimator)
    assert abs(ours - paper) <= TABLE4_PANEL_B_PEARSON_ABS_TOL, (
        f"Table 4 Panel B {period} {estimator}: ours={ours:.2f}%, "
        f"paper={paper:.2f}%, gap={abs(ours - paper):.2f}pp > "
        f"{TABLE4_PANEL_B_PEARSON_ABS_TOL}pp tolerance"
    )


def test_panel_b_csv_has_all_pinned_periods_and_estimators():
    """The CSV must at least cover the pinned periods x available estimators."""
    df = _panel_b()
    missing_periods = set(TABLE4_PANEL_B_PIN_PERIODS) - set(df.index)
    assert not missing_periods, (
        f"{_PANEL_B_CSV.name} is missing pinned periods: {sorted(missing_periods)}"
    )
    missing_cols = set(TABLE3_AVAILABLE_ESTIMATORS) - set(df.columns)
    assert not missing_cols, (
        f"{_PANEL_B_CSV.name} is missing estimator columns: {sorted(missing_cols)}"
    )
