"""Always-run Table 4 pipeline tests: hand-derived groups, metrics and actual I/O."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from empirical_sample import TABLE3_METHODS
import report_table4 as report


@pytest.fixture
def inputs():
    rows = []
    for month in pd.to_datetime(
        ["2008-01-31", "2010-12-31", "2021-12-31", "2022-01-31"]
    ):
        for i in range(1, 11):
            hj = 0.001 * i + 0.00001 * month.year
            rows.append(
                dict(
                    permno=i,
                    month=month,
                    hj=hj,
                    common_sample_8=True,
                    exchange_code=(i % 3) + 1,
                    market_cap=i * 100.0,
                    n_trades=i * 100,
                    n_taq_days=10,
                    **{m: hj * (1 + j / 20) for j, m in enumerate(TABLE3_METHODS)},
                )
            )
    p = pd.DataFrame(rows)
    return p, p[["permno", "month", "market_cap"]].copy()


def test_periods_pool_observations_and_report_unavailable_history(inputs):
    p, _ = inputs
    t = report.period_corr(p[p.month < "2022-01-01"]).set_index("period")
    assert list(t.index) == list(report.TABLE4_PANEL_B)
    assert t.loc["1993-1996", "n_stock_months"] == 0
    assert t.loc["1993-1996", report.LABELS].isna().all()
    assert t.loc["2008-2011", "coverage_status"] == "partial_period"
    sub = p[p.month.dt.year.between(2008, 2011)]
    assert t.loc["2008-2011", "EDGE"] == pytest.approx(100 * sub.edge.corr(sub.hj))
    post = report.period_corr(p[p.month >= "2022-01-01"], "post_paper")
    assert post.period.tolist() == ["2022-2024"]
    assert post.n_stock_months.tolist() == [10]


def test_size_uses_last_crsp_row_without_backfill_or_future_information(inputs):
    p, size = inputs
    # CRSP month without a TAQ match must still determine last listing size.
    extra = pd.DataFrame(
        dict(
            permno=[1, 2],
            month=pd.to_datetime(["2021-12-31"] * 2),
            market_cap=[9999.0, np.nan],
        )
    )
    size = pd.concat(
        [size[~((size.permno.isin([1, 2])) & (size.month == "2021-12-31"))], extra]
    )
    size.loc[size.month >= "2022-01-01", "market_cap"] = 1e9
    sub = p[(p.month < "2022-01-01") & ~((p.permno == 1) & (p.month == "2021-12-31"))]
    m, _ = report.stock_groups(
        sub, size, pd.Timestamp("2003-10-01"), pd.Timestamp("2021-12-31")
    )
    m = m.set_index("permno")
    assert m.loc[1, "market_cap"] == 9999
    assert m.loc[1, "size_quintile"] == 5
    assert pd.isna(m.loc[2, "size_quintile"])  # no earlier valid cap substitution
    assert m.loc[3, "market_cap"] == 300


def test_trading_frequency_weights_days_and_rejects_incomplete_stock(inputs):
    p, size = inputs
    p = p.iloc[:20].copy()
    p.loc[p.permno == 1, "n_trades"] = [100, 900]
    p.loc[p.permno == 1, "n_taq_days"] = [1, 9]
    p.loc[p.index[1], "n_trades"] = np.nan
    m, _ = report.stock_groups(
        p, size, pd.Timestamp("2003-10-01"), pd.Timestamp("2021-12-31")
    )
    m = m.set_index("permno")
    assert m.loc[1, "mean_daily_trades"] == 100
    assert pd.isna(m.loc[2, "numtrd_quintile"])
    assert m.loc[1, "mean_hj"] == pytest.approx(p.loc[p.permno == 1, "hj"].mean())


def test_quintiles_are_stock_level_and_ties_do_not_depend_on_order():
    values = pd.Series(range(1, 11), index=range(10))
    groups, _ = report.quintiles(values)
    assert groups.tolist() == [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    tied = pd.Series([1.0, 1.0, 1.0, 2.0, 3.0, 3.0], index=[9, 2, 3, 4, 5, 6])
    a, _ = report.quintiles(tied)
    b, _ = report.quintiles(tied.sample(frac=1, random_state=1))
    pd.testing.assert_series_equal(a.sort_index(), b.sort_index())
    assert a.loc[[9, 2, 3]].nunique() == 1


def test_eight_method_sample_and_group_loss_are_visible(inputs):
    p, size = inputs
    p = p[p.month < "2022-01-01"].copy()
    p.loc[0, "ohl"] = np.nan
    p.loc[0, "common_sample_8"] = False
    size.loc[(size.permno == 2) & (size.month == "2021-12-31"), "market_cap"] = np.nan
    panels, m, cuts, loss = report.build_panels(p, size, "paper_window")
    assert len(m) == 10 and len(cuts) == 12
    assert panels["c"].size_quintile.tolist() == [1, 2, 3, 4, 5]
    assert panels["a"].n_stock_months.sum() == 29
    assert panels["c"].n_stock_months.sum() == 26
    assert loss.set_index("panel").loc["c", "excluded_stock_months"] == 3
    for letter in "abcde":
        assert set(report.LABELS) <= set(panels[letter].columns)


def test_pooled_correlation_is_not_mean_of_stock_correlations():
    p = pd.DataFrame(
        {
            "permno": [1, 1, 2, 2],
            "month": pd.to_datetime(["2021-01-31", "2021-02-28"] * 2),
            "hj": [1.0, 2.0, 10.0, 20.0],
        }
    )
    for method in TABLE3_METHODS:
        p[method] = [2.0, 1.0, 20.0, 10.0]
    row = report.correlation_row(p)
    assert row["EDGE"] == pytest.approx(100 * np.corrcoef(p.edge, p.hj)[0, 1])
    assert row["EDGE"] > 0  # each individual stock's time-series correlation is -1


def test_actual_writer_and_saved_outputs(tmp_path, inputs):
    p, size = inputs
    # Deliberately let a component beat EDGE; output validity is not dominance.
    p.edge = p.hj**2
    out = tmp_path / "output"
    data = tmp_path / "data"
    result = report.write_table4(p, size, out, data)
    assert result["passed"]
    assert result["methods"] == report.LABELS
    for window in ["paper_window", "extended", "post_paper"]:
        for letter in "abcde":
            path = out / f"table4_panel_{letter}_{window}.csv"
            frame = pd.read_csv(path)
            assert list(frame.loc[:, report.LABELS].columns) == report.LABELS
            assert (out / f"table4_panel_{letter}_{window}.tex").exists()
        assert pd.read_csv(
            out / f"table4_panel_c_{window}.csv"
        ).size_quintile.tolist() == [1, 2, 3, 4, 5]
        assert len(pd.read_parquet(data / f"table4_memberships_{window}.parquet")) == 10
    assert "0 of 3" in (out / "table4_panel_a_paper_window_caption.txt").read_text()
    diff = pd.read_csv(out / "table4_diffs_paper_window.csv")
    assert len(diff) == 25 * 8
    early = diff[(diff.panel == "b") & (diff.group == "1993-1996")]
    assert early.ours.isna().all() and early.comparison_basis.eq("unavailable").all()
    # A failed rerun must not leave a stale success marker.
    p.loc[0, "common_sample_8"] = False
    with pytest.raises(ValueError, match="disagrees"):
        report.write_table4(p, size, out, data)
    assert not (out / "table4_validation.json").exists()


def test_table4_doit_dependencies_and_targets(tmp_path, monkeypatch):
    from doit.cmd_base import ModuleTaskLoader
    from doit.doit_cmd import DoitMain

    root = Path(__file__).resolve().parents[2]
    monkeypatch.chdir(root)
    spec = importlib.util.spec_from_file_location("table4_dodo", root / "dodo.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.DATA_DIR = tmp_path / "data"
    mod.OUTPUT_DIR = tmp_path / "output"
    task = mod.task_table4()
    for name in [
        "src/report_table4.py",
        "src/empirical_sample.py",
        "src/empirical_groups.py",
        "src/analyze_crsp_taq.py",
    ]:
        assert name in task["file_dep"]
    assert mod.DATA_DIR / "crsp_daily/clean/monthly_size.parquet" in task["file_dep"]
    figure_task = mod.task_crsp_taq_report()
    assert "src/empirical_groups.py" in figure_task["file_dep"]
    assert mod.DATA_DIR / "crsp_daily/clean/monthly_size.parquet" in figure_task["file_dep"]
    assert (
        mod.OUTPUT_DIR / "crsp_taq/table4_panel_c_paper_window.csv" in task["targets"]
    )
    # Exercise the real dependency graph in isolation; never write synthetic
    # output to the user's real directories.
    calls = []
    for path in task["file_dep"]:
        if isinstance(path, Path):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("input")

    def produce():
        calls.append(1)
        for path in task["targets"]:
            assert path.is_relative_to(tmp_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("output")

    task["actions"] = [produce]
    ns = {
        "DOIT_CONFIG": {"backend": "json", "dep_file": str(tmp_path / "doit.json")},
        "task_table4": lambda: dict(task),
    }
    assert DoitMain(ModuleTaskLoader(ns)).run(["table4"]) == 0
    assert len(calls) == 1
    assert DoitMain(ModuleTaskLoader(ns)).run(["table4"]) == 0 and len(calls) == 1
    (mod.DATA_DIR / "crsp_daily/clean/monthly_size.parquet").write_text("updated")
    assert DoitMain(ModuleTaskLoader(ns)).run(["table4"]) == 0 and len(calls) == 2


def test_figure5_and_table4_share_final_size_missingness_and_ties(inputs):
    from analyze_crsp_taq import last_observed_size, size_deciles, decile_corr
    from empirical_groups import window_bounds

    p, size = inputs
    sub = p[p.month < "2022-01-01"].copy()
    # Final CRSP observations need not have a matched TAQ row. An earlier
    # usable cap must not conceal a missing final cap, and future values
    # must not affect the paper window. Stocks 3 and 4 have an exact tie.
    sub = sub[~((sub.permno.isin([1, 2])) & (sub.month == "2021-12-31"))]
    size.loc[(size.permno == 1) & (size.month == "2021-12-31"), "market_cap"] = 9999
    size.loc[(size.permno == 2) & (size.month == "2021-12-31"), "market_cap"] = np.nan
    size.loc[size.permno.isin([3, 4]), "market_cap"] = 350
    size.loc[size.month >= "2022-01-01", "market_cap"] = 1e9
    bounds = window_bounds("paper_window")
    members, _ = report.stock_groups(sub, size, *bounds)
    members = members.set_index("permno")
    last = last_observed_size(size, *bounds)
    dec = size_deciles(sub, last)
    assigned = sub.assign(size_decile=dec).groupby("permno").size_decile.first()
    assert assigned.loc[1] == 10 and members.loc[1, "size_quintile"] == 5
    assert pd.isna(assigned.loc[2]) and pd.isna(members.loc[2, "size_quintile"])
    assert assigned.loc[3] == assigned.loc[4]
    assert members.loc[3, "size_quintile"] == members.loc[4, "size_quintile"]
    pd.testing.assert_series_equal(
        assigned.isna(), members.size_quintile.isna(), check_names=False,
    )
    # The five quintile boundaries coincide with every other decile boundary.
    pd.testing.assert_series_equal(
        ((assigned + 1) // 2), members.size_quintile, check_names=False,
    )
    shuffled = size_deciles(sub.sample(frac=1, random_state=1), last.sample(frac=1))
    pd.testing.assert_series_equal(dec.sort_index(), shuffled.sort_index())
    all_missing = sub.assign(size_decile=pd.Series(pd.NA, index=sub.index, dtype="Int64"))
    empty = decile_corr(all_missing)
    assert empty.index.tolist() == list(range(1, 11)) and empty.isna().all().all()
