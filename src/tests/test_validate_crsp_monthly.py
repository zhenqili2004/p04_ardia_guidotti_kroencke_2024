"""Monthly coverage follows the configured window and checks actual date keys."""

import json
import sys

import pandas as pd
import pytest

import validate_crsp_monthly as monthly
from settings import START_DATE, END_DATE, PAPER_SAMPLE_END
from validate_crsp_monthly import month_coverage


@pytest.mark.parametrize("end, count", [("2021-12-31", 344), ("2024-12-31", 380)])
def test_complete_paper_and_update_windows(end, count):
    months = pd.date_range("1993-05-31", end, freq="ME")
    assert month_coverage(months, "1993-05-01", end) == {
        "expected_months": count,
        "missing_months": [],
        "unexpected_months": [],
    }


@pytest.mark.parametrize("missing", ["1993-05-31", "2023-06-30", "2024-12-31"])
def test_missing_boundary_or_internal_month_is_reported(missing):
    months = pd.date_range("1993-05-31", "2024-12-31", freq="ME")
    result = month_coverage(months.drop(pd.Timestamp(missing)), "1993-05-01", "2024-12-31")
    assert result["missing_months"] == [missing]
    assert result["unexpected_months"] == []


@pytest.mark.parametrize("replacement", ["1993-04-30", "2025-01-31", "2024-12-30"])
def test_same_count_cannot_hide_wrong_month_keys(replacement):
    months = pd.date_range("1993-05-31", "2024-12-31", freq="ME")
    months = months[:-1].append(pd.DatetimeIndex([replacement]))
    assert len(months) == 380
    result = month_coverage(months, "1993-05-01", "2024-12-31")
    assert result["missing_months"] == ["2024-12-31"]
    assert result["unexpected_months"] == [replacement]


def test_empty_saved_window_reports_missing_months():
    assert month_coverage([], "2024-11-01", "2024-12-31") == {
        "expected_months": 2,
        "missing_months": ["2024-11-30", "2024-12-31"],
        "unexpected_months": [],
    }


@pytest.mark.parametrize("missing", [None, "2023-06-30"])
def test_entry_point_validates_the_configured_update_window(tmp_path, monkeypatch, missing):
    """Real saved partitions exercise the production check, not just its helper."""
    assert START_DATE == monthly.CRSP_CORE_START
    assert END_DATE == monthly.CRSP_CORE_END
    assert PAPER_SAMPLE_END == pd.Timestamp("2021-12-31")
    dates = pd.date_range("1993-05-31", "2024-12-31", freq="ME")
    if missing:
        dates = dates.drop(pd.Timestamp(missing))
    frame = pd.DataFrame({"permno": 1, "month": dates, "n_invalid_factors": 0})
    columns = {}
    for prefix in monthly.VARIANTS:
        for method in monthly.ALL_METHODS:
            columns[prefix + method] = 0.01
            columns[prefix + method + "_status"] = "ok"
            signed_col = "cs_signed" if method == "cs" else method + "_s2"
            columns[prefix + signed_col] = 0.01 if method == "cs" else 0.0001
            if method in monthly.COMPONENT_METHODS:
                columns[prefix + method + "_signed"] = 0.01
                columns[prefix + method + "_pairs"] = 2
        columns[prefix + "common_sample"] = True
        columns[prefix + "common_sample_8"] = True
        columns[prefix + "edge_abs"] = 0.01
    frame = pd.concat([frame, pd.DataFrame(columns, index=frame.index)], axis=1)
    data, out = tmp_path / "data", tmp_path / "out"
    root = data / "crsp_daily"
    (root / "monthly").mkdir(parents=True)
    (root / "clean").mkdir()
    (root / "monthly/complete.json").write_text(json.dumps({"fingerprint": "synthetic"}))
    frame[["permno", "month"]].assign(n_sample=1).to_parquet(
        root / "clean/stock_month_coverage.parquet", index=False
    )
    for year, part in frame.groupby(frame.month.dt.year):
        part.to_parquet(root / "monthly" / f"estimates_{year}.parquet", index=False)
    monkeypatch.setattr(monthly, "config", lambda key: {"DATA_DIR": data, "OUTPUT_DIR": out}[key])
    monkeypatch.setattr(sys, "argv", ["validate_crsp_monthly.py"])
    if missing:
        with pytest.raises(RuntimeError, match="Core window missing_months: 2023-06-30"):
            monthly.main()
    else:
        monthly.main()
    result = json.loads((out / "crsp_monthly/validation.json").read_text())
    assert result["month_coverage"]["expected_months"] == 380
    assert result["months"] == (379 if missing else 380)
    assert bool(result["failures"]) == bool(missing)
