"""Tests for the Part C TAQ benchmark: identifier matching, HJ, merge, metrics.

All but the last test use small hand-built frames and run in CI. The last one
checks the recorded data-validation results and needs the WRDS-built data.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analyze_crsp_taq import cross_sectional_corr, log_errors, size_deciles, table3
from build_taq_benchmark import attach_cusip, match_crsp, monthly_hj, reconcile_link
from merge_crsp_taq import merge_panel
from settings import config

D1, D2 = pd.Timestamp("2010-06-01"), pd.Timestamp("2010-06-02")


def iid(rows):
    cols = [
        "date",
        "sym_root",
        "sym_suffix",
        "n_trades",
        "es_ave",
        "es_dw",
        "es_sw",
        "qs_tw",
    ]
    f = pd.DataFrame(rows, columns=cols)
    f["sym_suffix"] = f.sym_suffix.astype("string")
    return f


def history():
    return pd.DataFrame(
        {
            "permno": [14593, 17778, 83443, 50000],
            "valid_from": pd.to_datetime(["2000-01-01"] * 3 + ["2010-06-02"]),
            "valid_to": pd.to_datetime(["2020-12-31"] * 3 + ["2020-12-31"]),
            "cusip": ["03783310", "08467010", "08467070", "11111110"],
            "ticker": ["AAPL", "BRK", "BRK", "NEWT"],
        }
    )


def master():
    m = pd.DataFrame(
        {
            "date": [D1, D1, D1, D1, D2],
            "sym_root": ["AAPL", "BRK", "BRK", "NEWT", "NEWT"],
            "sym_suffix": [None, "A", "B", None, None],
            "cusip": ["037833100", "084670108", "084670702", "111111109", "111111109"],
        }
    )
    m["sym_suffix"] = m.sym_suffix.astype("string")
    return m


def test_attach_cusip_treats_missing_suffix_as_equal_and_flags_ambiguity():
    """A null suffix must join a null suffix; two CUSIPs for one key is ambiguous."""
    dup = pd.DataFrame(
        {"date": [D1, D1], "sym_root": ["DUP", "DUP"], "cusip": ["999", "888"]}
    )
    dup["sym_suffix"] = pd.array([pd.NA, pd.NA], dtype="string")
    m = pd.concat([master(), dup], ignore_index=True)
    t = iid(
        [
            [D1, "AAPL", None, 10, 0.001, 0.001, 0.001, 0.001],
            [D1, "DUP", None, 10, 0.001, 0.001, 0.001, 0.001],
            [D1, "ZZZ", None, 10, 0.001, 0.001, 0.001, 0.001],
        ]
    )
    out = attach_cusip(t, m)
    assert out.cusip.iloc[0] == "037833100"
    assert out.cusip_status.tolist() == ["ok", "ambiguous_cusip", "no_master_cusip"]


def test_match_requires_cusip_ticker_and_valid_date():
    """Share classes split by CUSIP; identifiers outside their interval never match."""
    t = iid(
        [
            [D1, "AAPL", None, 10, 0.001, 0.001, 0.001, 0.001],
            [D1, "BRK", "A", 10, 0.001, 0.001, 0.001, 0.001],
            [D1, "BRK", "B", 10, 0.001, 0.001, 0.001, 0.001],
            [D1, "NEWT", None, 10, 0.001, 0.001, 0.001, 0.001],
            [D2, "NEWT", None, 10, 0.001, 0.001, 0.001, 0.001],
        ]
    )
    matched, counts = match_crsp(attach_cusip(t, master()), history())
    got = dict(
        zip(zip(matched.date, matched.sym_root, matched.sym_suffix), matched.permno)
    )
    assert got == {
        (D1, "AAPL", ""): 14593,
        (D1, "BRK", "A"): 17778,
        (D1, "BRK", "B"): 83443,
        (D2, "NEWT", ""): 50000,
    }
    assert counts["matched_unique"] == 4


def test_match_drops_ticker_mismatch_and_ambiguous_permnos():
    h = history()
    h.loc[0, "ticker"] = "APPL"  # CUSIP agrees, ticker does not -> no match
    dup = pd.DataFrame(
        {
            "permno": [99999],
            "valid_from": [pd.Timestamp("2000-01-01")],
            "valid_to": [pd.Timestamp("2020-12-31")],
            "cusip": ["08467010"],
            "ticker": ["BRK"],
        }
    )
    t = iid(
        [
            [D1, "AAPL", None, 10, 0.001, 0.001, 0.001, 0.001],
            [D1, "BRK", "A", 10, 0.001, 0.001, 0.001, 0.001],
        ]
    )
    matched, counts = match_crsp(attach_cusip(t, master()), pd.concat([h, dup]))
    assert matched.empty
    assert counts["dropped_symbol_to_many_permnos"] == 2


def test_monthly_hj_is_root_mean_square_after_pooled_winsorizing():
    """RMS by stock-month; the cap is the month's pooled 99.5th percentile."""
    dates = pd.bdate_range("2010-06-01", periods=20)
    rows = [[d, 1, 100, 0.01, 0.01, 0.01, 0.02] for d in dates]
    rows += [[d, 2, 100, 0.02, np.nan, 0.02, 0.03] for d in dates]
    rows[-1][3] = 10.0  # one extreme day for stock 2
    daily = pd.DataFrame(
        rows,
        columns=["date", "permno", "n_trades", "es_ave", "es_dw", "es_sw", "qs_tw"],
    )
    out = monthly_hj(daily).set_index("permno")
    cap = daily.es_ave.quantile(0.995)
    expected2 = np.sqrt((19 * 0.02**2 + min(10.0, cap) ** 2) / 20)
    assert out.loc[1, "hj"] == pytest.approx(0.01)
    assert out.loc[2, "hj"] == pytest.approx(expected2)
    assert out.loc[2, "hj"] < 10.0
    assert out.loc[1, "n_taq_days"] == 20
    assert np.isnan(out.loc[2, "hj_dw"]) and out.loc[2, "n_hj_dw_days"] == 0
    assert out.month.iloc[0] == pd.Timestamp("2010-06-30")


def test_reconcile_link_counts_agreement():
    matched = pd.DataFrame(
        {
            "date": [D1, D1],
            "sym_root": ["A", "B"],
            "sym_suffix": ["", ""],
            "permno": [1, 2],
        }
    )
    link = pd.DataFrame(
        {
            "date": [D1, D1],
            "sym_root": ["A", "B"],
            "sym_suffix": [pd.NA, pd.NA],
            "permno": [1, 3],
        }
    )
    assert reconcile_link(matched, link) == {
        "our_matches": 2,
        "in_wrds_link": 2,
        "same_permno": 1,
    }


def test_merge_keeps_only_taq_covered_common_sample_months():
    m = pd.Timestamp("2010-06-30")
    crsp = pd.DataFrame(
        {
            "permno": [1, 2, 3, 4],
            "month": m,
            "edge": 0.01,
            "ar": 0.01,
            "cs": 0.01,
            "roll": 0.01,
            "common_sample": [True, True, False, True],
        }
    )
    hj = pd.DataFrame(
        {
            "permno": [1, 3, 4],
            "month": m,
            "hj": [0.01, 0.01, np.nan],
            "hj_dw": 0.0,
            "hj_sw": 0.0,
            "qs": 0.0,
            "n_taq_days": 20,
            "n_trades": 1,
        }
    )
    panel, counts = merge_panel(crsp, hj)
    assert panel.permno.tolist() == [1]
    assert counts.stock_months.tolist() == [4, 3, 2, 1]
    assert counts.dropped.tolist() == [0, 1, 1, 1]


def test_table3_metrics_on_known_values():
    panel = pd.DataFrame(
        {
            "hj": [0.01, 0.02, 0.04],
            "edge": [0.01, 0.02, 0.04],
            "ar": [0.0, 0.02, 0.04],
            "cs": [0.02, 0.04, 0.08],
            "roll": [0.01, 0.02, 0.04],
        }
    )
    t = table3(panel).set_index("Estimator")
    assert t.loc["EDGE", "CorP (%)"] == pytest.approx(100)
    assert t.loc["EDGE", "MAPE (%)"] == pytest.approx(0) and t.loc[
        "EDGE", "RMSE"
    ] == pytest.approx(0)
    assert t.loc["AR", "FNPE (%)"] == pytest.approx(100 / 3)
    assert t.loc["CS", "RMSE"] == pytest.approx(np.log(2))
    assert np.isnan(t.loc["HJ", "CorP (%)"])


def test_log_errors_ignore_zero_estimates():
    mape, rmse = log_errors(np.array([0.0, 0.02]), np.array([0.01, 0.02]))
    assert mape == pytest.approx(0) and rmse == pytest.approx(0)


def test_cross_sectional_corr_and_size_deciles():
    rng = np.random.default_rng(0)
    n = 40
    hj = rng.uniform(0.001, 0.05, n)
    panel = pd.DataFrame(
        {
            "month": pd.Timestamp("2010-06-30"),
            "permno": range(n),
            "hj": hj,
            "edge": hj,
            "ar": -hj,
            "cs": hj,
            "roll": hj,
        }
    )
    cs = cross_sectional_corr(panel)
    assert cs.loc[pd.Timestamp("2010-06-30"), "EDGE"] == pytest.approx(1)
    assert cs.loc[pd.Timestamp("2010-06-30"), "AR"] == pytest.approx(-1)
    last = pd.DataFrame({"permno": range(n), "market_cap": np.arange(n, 0, -1) * 1e6})
    dec = size_deciles(panel, last)
    assert dec.iloc[0] == 10 and dec.iloc[-1] == 1
    assert dec.value_counts().eq(4).all()


@pytest.mark.wrds
def test_recorded_validation_results_pass():
    """Data validation thresholds, fixed in report_taq_validation.py, all pass."""
    path = Path(config("OUTPUT_DIR")) / "taq" / "validation.json"
    if not path.exists():
        pytest.skip("Run `doit taq_validation` first.")
    results = json.loads(path.read_text())
    assert results["crsp_coverage_pass"], results["crsp_coverage"]
    assert results["link_agreement_pass"], results["link_agreement"]
    assert results["median_hj_to_qs_pass"], results["median_hj_to_qs"]


def test_attach_cusip_fills_only_days_missing_from_master():
    """A day absent from the whole master borrows the nearest date's CUSIP;
    a symbol absent on a day the master does cover stays unmatched."""
    d3, far = pd.Timestamp("2010-06-03"), pd.Timestamp("2010-09-01")
    t = iid(
        [
            [d3, "AAPL", None, 10, 0.001, 0.001, 0.001, 0.001],
            [D2, "AAPL", None, 10, 0.001, 0.001, 0.001, 0.001],
            [far, "AAPL", None, 10, 0.001, 0.001, 0.001, 0.001],
        ]
    )
    out = attach_cusip(t, master())
    assert out.cusip_status.tolist() == [
        "nearest_master_date",
        "no_master_cusip",
        "no_master_cusip",
    ]
    assert out.cusip.iloc[0] == "037833100"
