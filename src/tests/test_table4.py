"""Saved-data numerical checks adapted from PR #33 (cf78e0c).

The production writer is report_table4.py (doit table4). Existing 3pp checks
remain limited to four core estimators in three fully covered periods; Roll's
known discrepancies remain visible as expected failures. These engineering
tolerances were committed after initial results, not prospectively registered.
The companion test_table4_production.py exercises the writer without WRDS and
never skips for absent proprietary inputs.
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
    (so they match the recorded ``TABLE4_PANEL_B`` tuples).
    """
    if not _PANEL_B_CSV.exists():
        pytest.skip(f"{_PANEL_B_CSV.name} not built; run python -m doit table4")
    df = pd.read_csv(_PANEL_B_CSV)
    assert "period" in df.columns, f"{_PANEL_B_CSV.name} is missing a 'period' column"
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
    missing_cols = set(TABLE3_ESTIMATORS) - set(df.columns)
    assert not missing_cols, (
        f"{_PANEL_B_CSV.name} is missing estimator columns: {sorted(missing_cols)}"
    )
