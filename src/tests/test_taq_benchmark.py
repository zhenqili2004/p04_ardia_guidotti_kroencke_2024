"""Tests for the Part C TAQ benchmark: identifier matching, HJ, merge, metrics.

All but the last test use small hand-built frames and run in CI. The last one
checks the recorded data-validation results and needs the WRDS-built data.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analyze_crsp_taq import (
    cross_sectional_corr,
    fig4_caption,
    last_observed_size,
    log_errors,
    size_deciles,
    split_windows,
    table3,
    table3_diffs,
    window_table3,
)
from build_taq_benchmark import attach_cusip, match_crsp, monthly_hj, reconcile_link
import merge_crsp_taq
from merge_crsp_taq import load_crsp_months, merge_panel
from pull_taq import (
    extract,
    iid_query,
    is_cached,
    link_query,
    plan_pulls,
)
from report_taq_validation import build_validation_table, link_metrics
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
            "ohl": 0.01, "chl": 0.01, "ohlc": 0.01, "chlo": 0.01,
            "common_sample_8": True,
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
    assert counts.stock_months.tolist() == [4, 3, 2, 1, 1]
    assert counts.dropped.tolist() == [0, 1, 1, 1, 0]


def test_table3_metrics_on_known_values():
    panel = pd.DataFrame(
        {
            "hj": [0.01, 0.02, 0.04],
            "edge": [0.01, 0.02, 0.04],
            "ar": [0.0, 0.02, 0.04],
            "cs": [0.02, 0.04, 0.08],
            "roll": [0.01, 0.02, 0.04],
            "ohl": [0.01, 0.02, 0.04], "chl": [0.01, 0.02, 0.04],
            "ohlc": [0.01, 0.02, 0.04], "chlo": [0.01, 0.02, 0.04],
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
    # n_valid counts non-missing months; n_log the positive ones MAPE/RMSE use.
    assert t.loc["AR", "n_valid"] == 3 and t.loc["AR", "n_log"] == 2
    assert t.loc["EDGE", "n_log"] == 3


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


def test_validation_table_and_json_use_the_same_link_definitions():
    """build_validation_table and link_metrics must share denominators.

    Earlier the per-year CSV divided same_permno by our_matches while the
    JSON aggregate divided by in_wrds_link, producing contradictory headline
    numbers (~72% in the table, ~99.98% in the JSON). Hand-build three years
    where the aggregate link_agreement is 90 / 100 = 0.9 and link_coverage
    is 100 / 160 = 0.625, and assert that the table's weighted sums reproduce
    them exactly. If either function changes denominator unilaterally, this
    test fails.
    """
    counts = pd.DataFrame({"year": [2003, 2004, 2005], "matched_unique": [50, 60, 50]})
    yearly_coverage = pd.DataFrame(
        {
            "crsp": [100, 120, 100],
            "with_hj": [95, 115, 98],
            "crsp_coverage_%": [95.0, 95.8, 98.0],
        },
        index=pd.Index([2003, 2004, 2005], name="year"),
    )
    recon = pd.DataFrame(
        {
            "year": [2003, 2004, 2005],
            "our_matches": [50, 60, 50],
            # in_wrds_link totals 100 across years (36% below our_matches)
            "in_wrds_link": [30, 40, 30],
            # same_permno totals 90 → aggregate agreement 90/100 = 0.9
            "same_permno": [27, 36, 27],
        }
    )

    table = build_validation_table(counts, yearly_coverage, recon)
    agg = link_metrics(recon)

    assert set(table.columns) >= {"link_agreement_%", "link_coverage_%"}
    # Per-year agreement must use in_wrds_link as its denominator.
    assert table.loc[2003, "link_agreement_%"] == pytest.approx(100 * 27 / 30)
    assert table.loc[2004, "link_agreement_%"] == pytest.approx(100 * 36 / 40)
    # Per-year coverage must be in_wrds_link / our_matches.
    assert table.loc[2003, "link_coverage_%"] == pytest.approx(100 * 30 / 50)
    # The table's weighted aggregate equals the JSON's aggregate, bit for bit.
    weighted_agreement = 100 * table.same_permno.sum() / table.in_wrds_link.sum()
    weighted_coverage = 100 * table.in_wrds_link.sum() / table.our_matches.sum()
    assert weighted_agreement == pytest.approx(100 * agg["agreement"])
    assert weighted_coverage == pytest.approx(100 * agg["coverage"])
    # The specific numbers the test was written to pin.
    assert agg["agreement"] == pytest.approx(0.9)
    assert agg["coverage"] == pytest.approx(0.625)


def _touch_year(raw, year):
    for name in ("iid", "master", "link"):
        (raw / f"{name}_{year}.parquet").write_bytes(b"x")


def test_plan_pulls_treats_matching_fingerprint_as_cached(tmp_path):
    """iid/link with stored query + bounds matching current, master with
    matching bounds → nothing pending, so the caller can skip WRDS entirely.
    """
    from pull_taq import year_bounds

    year = next(iter(_single_year()))
    bounds = [str(b) for b in year_bounds(year)]
    _touch_year(tmp_path, year)
    manifest = {
        f"iid_{year}": {"query": iid_query(year), "bounds": bounds},
        f"link_{year}": {"query": link_query(year), "bounds": bounds},
        f"master_{year}": {"query": "anything", "bounds": bounds},
    }
    assert plan_pulls([year], manifest, tmp_path) == []


def test_plan_pulls_reschedules_when_stored_query_differs(tmp_path):
    """iid's stored query differing from current → only iid is pending."""
    from pull_taq import year_bounds

    year = next(iter(_single_year()))
    bounds = [str(b) for b in year_bounds(year)]
    _touch_year(tmp_path, year)
    manifest = {
        f"iid_{year}": {"query": "SELECT 1", "bounds": bounds},
        f"link_{year}": {"query": link_query(year), "bounds": bounds},
        f"master_{year}": {"query": "anything", "bounds": bounds},
    }
    pending = plan_pulls([year], manifest, tmp_path)
    assert [(y, n) for y, n, _, _ in pending] == [(year, "iid")]


def test_plan_pulls_reschedules_when_stored_bounds_differ(tmp_path):
    """Bounds changed → every job for that year is pending, master included."""
    year = next(iter(_single_year()))
    stale_bounds = ["1999-01-01", "1999-12-31"]
    _touch_year(tmp_path, year)
    manifest = {
        f"iid_{year}": {"query": iid_query(year), "bounds": stale_bounds},
        f"link_{year}": {"query": link_query(year), "bounds": stale_bounds},
        f"master_{year}": {"query": "anything", "bounds": stale_bounds},
    }
    pending = plan_pulls([year], manifest, tmp_path)
    assert sorted(n for _, n, _, _ in pending) == ["iid", "link", "master"]


def test_plan_pulls_schedules_missing_files_regardless_of_manifest(tmp_path):
    """Manifest fingerprint OK but the file was deleted → still pending."""
    from pull_taq import year_bounds

    year = next(iter(_single_year()))
    bounds = [str(b) for b in year_bounds(year)]
    # Touch only iid and link; master's file is missing.
    (tmp_path / f"iid_{year}.parquet").write_bytes(b"x")
    (tmp_path / f"link_{year}.parquet").write_bytes(b"x")
    manifest = {
        f"iid_{year}": {"query": iid_query(year), "bounds": bounds},
        f"link_{year}": {"query": link_query(year), "bounds": bounds},
        f"master_{year}": {"query": "anything", "bounds": bounds},
    }
    pending = plan_pulls([year], manifest, tmp_path)
    assert [n for _, n, _, _ in pending] == ["master"]


def test_is_cached_requires_file_and_manifest_entry(tmp_path):
    bounds = ("2020-01-01", "2020-12-31")
    path = tmp_path / "iid_2020.parquet"
    # No file → not cached even if the manifest entry matches.
    assert not is_cached(path, {"bounds": list(bounds), "query": "Q"}, bounds, "Q")
    path.write_bytes(b"x")
    # No manifest entry → not cached.
    assert not is_cached(path, None, bounds, "Q")
    # Both present + fingerprint matches → cached.
    assert is_cached(path, {"bounds": list(bounds), "query": "Q"}, bounds, "Q")
    # Master (expected_sql=None) → bounds alone decide.
    assert is_cached(path, {"bounds": list(bounds), "query": "any"}, bounds)


def _single_year():
    """Any one year of the configured benchmark window."""
    from pull_taq import years

    return [next(iter(years()))]


def test_link_metrics_returns_nan_on_empty_reconciliation():
    """No matches → agreement and coverage are NaN, not ZeroDivisionError."""
    empty = pd.DataFrame(
        {"our_matches": [0, 0], "in_wrds_link": [0, 0], "same_permno": [0, 0]}
    )
    m = link_metrics(empty)
    assert np.isnan(m["agreement"])
    assert np.isnan(m["coverage"])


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


def window_panel():
    """Two stocks, Nov 2021 - Feb 2022: two months on each side of the paper end."""
    months = pd.to_datetime(["2021-11-30", "2021-12-31", "2022-01-31", "2022-02-28"])
    rows = []
    for permno, cap0 in [(1, 100.0), (2, 50.0)]:
        for k, m in enumerate(months):
            # Stock 2 quadruples every month, so its last cap depends on the window.
            cap = cap0 * (4.0**k if permno == 2 else 1.0)
            hj = 0.01 * (k + 1) * permno
            rows.append(
                dict(
                    permno=permno,
                    month=m,
                    market_cap=cap,
                    hj=hj,
                    edge=hj,
                    ar=hj,
                    cs=hj / 2,
                    roll=hj * 2,
                    ohl=hj, chl=hj, ohlc=hj, chlo=hj, common_sample_8=True,
                )
            )
    return pd.DataFrame(rows)


def test_split_windows_cuts_at_the_paper_sample_end():
    w = split_windows(window_panel(), paper_end=pd.Timestamp("2021-12-31"))
    assert w["paper_window"].month.max() == pd.Timestamp("2021-12-31")
    assert w["post_paper"].month.min() == pd.Timestamp("2022-01-31")
    assert len(w["paper_window"]) + len(w["post_paper"]) == len(w["extended"]) == 8


def test_window_table3_records_realized_sample_and_handles_empty_window():
    panel = window_panel()
    t = window_table3(panel.loc[panel.month <= "2021-12-31"], "paper_window")
    assert set(t.window) == {"paper_window"}
    assert (t.sample_start == pd.Timestamp("2021-11-30").date()).all()
    assert (t.sample_end == pd.Timestamp("2021-12-31").date()).all()
    assert (t.n_stock_months == 4).all()
    assert list(t.Estimator) == ["EDGE", "OHLC", "CHLO", "OHL", "CHL", "AR", "CS", "ROLL", "HJ"]

    empty = window_table3(panel.iloc[0:0], "post_paper")
    assert empty.empty and {"window", "sample_end", "n_stock_months"} <= set(empty)


def test_last_observed_size_uses_only_months_inside_the_window():
    w = split_windows(window_panel(), paper_end=pd.Timestamp("2021-12-31"))
    paper = last_observed_size(w["paper_window"]).set_index("permno").market_cap
    full = last_observed_size(w["extended"]).set_index("permno").market_cap
    # Stock 2 is worth 200 in Dec 2021 (paper window) but 3,200 by Feb 2022.
    assert paper.to_dict() == {1: 100.0, 2: 200.0}
    assert full.to_dict() == {1: 100.0, 2: 3200.0}


class _Cursor:
    """Minimal stand-in for a psycopg2 named cursor over a fixed result."""

    def __init__(self, rows, names):
        self._rows, self.description = (
            list(rows),
            [type("C", (), {"name": n}) for n in names],
        )

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params):
        pass

    def fetchmany(self, n):
        out, self._rows = self._rows[:n], self._rows[n:]
        return out


class _Conn:
    def __init__(self, rows, names):
        self.rows, self.names = rows, names

    def cursor(self, name=None):
        return _Cursor(self.rows, self.names)


def test_extract_writes_empty_link_year_but_rejects_other_empty_queries(tmp_path):
    names = ["date", "sym_root", "sym_suffix", "permno", "ncusip", "match_lvl"]
    path = tmp_path / "link_2025.parquet"
    # WRDS's link ends in 2024: a 2025 link year is empty and must not stop the pull.
    assert extract(_Conn([], names), "sql", (), path, allow_empty=True) == 0
    link = pd.read_parquet(path)
    assert link.empty and list(link.columns) == names
    matched = pd.DataFrame(
        {"date": [D1], "sym_root": ["AAA"], "sym_suffix": [""], "permno": [1]}
    )
    assert reconcile_link(matched, link) == {
        "our_matches": 1,
        "in_wrds_link": 0,
        "same_permno": 0,
    }
    # Any other empty extract (IID, master) is still an error.
    with pytest.raises(RuntimeError, match="zero rows"):
        extract(_Conn([], names), "sql", (), tmp_path / "iid_2025.parquet")
    assert not (tmp_path / "iid_2025.parquet").exists()


def test_table3_diffs_uses_the_right_standard_error_per_metric():
    t3 = pd.DataFrame(
        [
            {
                "Estimator": "EDGE",
                "N": 10_000,
                "Mean (%)": 1.0,
                "Med (%)": 0.5,
                "Sd (%)": 2.0,
                "CorP (%)": 60.0,
                "CorS (%)": 50.0,
                "MAPE (%)": 20.0,
                "RMSE": 1.5,
                "FNPE (%)": 30.0,
            },
        ]
    )
    d = table3_diffs(t3, "paper_window").set_index("metric")
    # Paper's EDGE row: N 1,637,621, Mean 2.11, Sd 3.37, Cor_P 78.86, FNPE 25.63.
    n_p = 1_637_621
    assert d.loc["Mean (%)", "paper"] == 2.11
    assert d.loc["Mean (%)", "combined_se"] == pytest.approx(
        np.sqrt(2.0**2 / 10_000 + 3.37**2 / n_p)
    )
    se_r = 100 * np.sqrt((1 - 0.6**2) ** 2 / 9_997 + (1 - 0.7886**2) ** 2 / (n_p - 3))
    assert d.loc["CorP (%)", "combined_se"] == pytest.approx(se_r)
    assert d.loc["CorP (%)", "diff_se"] == pytest.approx((60.0 - 78.86) / se_r)
    se_p = 100 * np.sqrt(0.3 * 0.7 / 10_000 + 0.2563 * 0.7437 / n_p)
    assert d.loc["FNPE (%)", "combined_se"] == pytest.approx(se_p)
    # No sampling SE without the paper's micro data.
    assert d.loc["RMSE", "se_method"] == "none" and np.isnan(d.loc["RMSE", "diff_se"])
    assert set(d.window) == {"paper_window"}
    assert table3_diffs(t3.iloc[0:0], "post_paper").empty


def test_fig4_caption_splits_win_rate_only_when_later_months_exist():
    months = pd.date_range("2021-10-31", periods=4, freq="ME")
    cs = pd.DataFrame(
        {"EDGE": [0.9, 0.9, 0.9, 0.1], "CS": [0.1, 0.1, 0.1, 0.5]}, index=months
    )
    end = pd.Timestamp("2021-12-31")
    split = fig4_caption(cs, "Oct 2021 to Jan 2022", paper_end=end)
    assert "100% of the 3 months up to December 2021" in split
    assert "0% of the 1 months after it" in split
    only = fig4_caption(cs.loc[:end], "Oct to Dec 2021", paper_end=end)
    assert "after it" not in only


def test_load_crsp_months_stops_at_the_earlier_of_taq_and_crsp_end(
    tmp_path, monkeypatch
):
    pd.DataFrame(
        {
            "permno": [1, 1],
            "month": pd.to_datetime(["2021-11-30", "2021-12-31"]),
            "edge": 0.01,
            "ar": 0.01,
            "cs": 0.01,
            "roll": 0.01,
            "common_sample": True,
            "ohl": 0.01, "chl": 0.01, "ohlc": 0.01, "chlo": 0.01,
            "common_sample_8": True,
            "market_cap": 1.0,
        }
    ).to_parquet(tmp_path / "estimates_2021.parquet")
    # TAQ runs to 2024 but CRSP stops in 2021: no estimates_2022+ files exist.
    monkeypatch.setattr(
        merge_crsp_taq, "TAQ_BENCHMARK_START", pd.Timestamp("2021-01-01")
    )
    monkeypatch.setattr(merge_crsp_taq, "TAQ_BENCHMARK_END", pd.Timestamp("2024-12-31"))
    monkeypatch.setattr(merge_crsp_taq, "CRSP_CORE_END", pd.Timestamp("2021-12-31"))
    out = load_crsp_months(tmp_path, start=pd.Timestamp("2021-01-01"))
    assert out.month.max() == pd.Timestamp("2021-12-31") and len(out) == 2
