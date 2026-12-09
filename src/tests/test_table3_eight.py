"""Guard Table 3's paper-defined intersection and the real reporting entry point."""

import numpy as np
import pandas as pd
import pytest

import analyze_crsp_taq as analysis
from empirical_sample import TABLE3_METHODS, table3_sample
from merge_crsp_taq import load_crsp_months, merge_panel
from validate_table3_update import validate_update


@pytest.fixture
def panel():
    rows = []
    # Enough stocks to exercise Figure 4 as well as all three Table 3 windows.
    for month in pd.to_datetime(["2021-12-31", "2022-01-31"]):
        for i in range(40):
            hj = (i + 1) / 10000
            rows.append(
                dict(
                    permno=i,
                    month=month,
                    market_cap=i + 1,
                    hj=hj,
                    common_sample=True,
                    common_sample_8=True,
                    **{m: hj * (1 + j / 20) for j, m in enumerate(TABLE3_METHODS)},
                )
            )
    return pd.DataFrame(rows)


def test_shared_sample_excludes_missing_components_but_keeps_zeros(panel):
    panel.loc[0, "ohl"] = np.nan
    panel.loc[1, "chlo"] = np.inf
    panel.loc[[0, 1], "common_sample_8"] = False
    panel.loc[2, list(TABLE3_METHODS)] = 0.0
    panel.loc[3, "hj"] = np.inf
    selected = table3_sample(panel)
    assert len(selected) == len(panel) - 3
    assert selected.iloc[0].permno == 2
    table = analysis.table3(selected).set_index("Estimator")
    assert list(table.index) == [*TABLE3_METHODS.values(), "HJ"]
    assert table.N.eq(len(selected)).all()
    assert table.n_valid.eq(len(selected)).all()
    assert table.loc["OHL", "FNPE (%)"] == pytest.approx(100 / len(selected))
    assert table.loc["OHL", "n_log"] == len(selected) - 1


@pytest.mark.parametrize("column", ["ohl", "chlo", "common_sample_8"])
def test_stale_four_method_panel_fails_clearly(panel, column):
    with pytest.raises(ValueError, match="missing columns"):
        table3_sample(panel.drop(columns=column))


@pytest.mark.parametrize("bad_flag", [False, None, "False"])
def test_stale_or_missing_common_sample_flag_is_not_silently_coerced(panel, bad_flag):
    panel["common_sample_8"] = panel.common_sample_8.astype(object)
    panel.loc[0, "common_sample_8"] = bad_flag
    with pytest.raises(ValueError, match="common_sample_8"):
        table3_sample(panel)


def test_nonfinite_component_cannot_be_reported_as_common_sample(panel):
    panel.loc[0, "chl"] = np.nan
    with pytest.raises(ValueError, match="disagrees"):
        table3_sample(panel)
    with pytest.raises(ValueError, match="shared finite sample"):
        analysis.table3(panel)


def test_negative_final_component_is_rejected(panel):
    panel.loc[0, "ohlc"] = -0.01
    with pytest.raises(ValueError, match="nonnegative"):
        table3_sample(panel)


def test_component_rows_use_their_own_estimates():
    frame = pd.DataFrame({m: [0.01, 0.02, 0.04] for m in TABLE3_METHODS})
    frame["hj"] = [0.01, 0.02, 0.04]
    frame["chlo"] = [0.0, 0.02, 0.04]
    frame["ohl"] = [0.02, 0.04, 0.08]
    frame["chl"] = [0.04, 0.02, 0.01]
    rows = analysis.table3(frame).set_index("Estimator")
    assert rows.loc["OHLC", "RMSE"] == 0
    assert rows.loc["CHLO", "FNPE (%)"] == pytest.approx(100 / 3)
    assert rows.loc["CHLO", "n_log"] == 2
    assert rows.loc["OHL", "RMSE"] == pytest.approx(np.log(2))
    assert rows.loc["CHL", "CorS (%)"] == pytest.approx(-100)


def test_monthly_loader_merge_and_report_use_components(tmp_path, monkeypatch, panel):
    data, out = tmp_path / "data", tmp_path / "output"
    monthly = data / "crsp_daily/monthly"
    monthly.mkdir(parents=True)
    panel.loc[0, "ohl"] = np.nan
    panel.loc[0, "common_sample_8"] = False
    # A component can win: the report must not assume EDGE dominates all eight.
    for method in TABLE3_METHODS:
        panel[method] = panel[method] ** 1.2
    panel["ohlc"] = panel.hj
    panel["edge"] = panel.hj**2
    # This excluded row would materially change both figures if it leaked in.
    panel.loc[0, "edge"] = 1.0
    crsp = panel.drop(columns="hj")
    for year, frame in crsp.groupby(crsp.month.dt.year):
        frame.to_parquet(monthly / f"estimates_{year}.parquet")
    loaded = load_crsp_months(
        monthly, start=pd.Timestamp("2021-12-01"), end=pd.Timestamp("2022-01-31")
    )
    assert set(TABLE3_METHODS) <= set(loaded.columns)
    hj = panel[["permno", "month", "hj"]].assign(
        hj_dw=0.0, hj_sw=0.0, qs=0.0, n_taq_days=20, n_trades=100
    )
    merged, counts = merge_panel(loaded, hj)
    assert len(merged) == 80  # Broader coverage/baseline panel is retained.
    assert counts.stock_months.iloc[-2:].tolist() == [80, 79]
    (data / "crsp_taq").mkdir()
    merged.to_parquet(data / "crsp_taq/panel.parquet")
    monkeypatch.setattr(
        analysis, "config", lambda k: {"DATA_DIR": data, "OUTPUT_DIR": out}[k]
    )
    (data / "crsp_daily/clean").mkdir(parents=True, exist_ok=True)
    panel[["permno", "month", "market_cap"]].to_parquet(
        data / "crsp_daily/clean/monthly_size.parquet"
    )
    analysis.main()
    report = out / "crsp_taq"
    counts = pd.read_csv(report / "table3_sample_counts.csv").set_index("window")
    assert counts.loc["paper_window", "dropped_for_components"] == 1
    assert counts.loc["post_paper", "dropped_for_components"] == 0
    for name, sub in analysis.split_windows(merged).items():
        table = pd.read_csv(report / f"table3_{name}.csv")
        assert table.Estimator.tolist() == [*TABLE3_METHODS.values(), "HJ"]
        assert table.N.eq(len(table3_sample(sub))).all()
        baseline = pd.read_csv(report / f"table3_four_method_{name}.csv")
        expected = analysis.window_table3(sub, name, methods=analysis.METHODS)
        assert baseline.Estimator.tolist() == ["EDGE", "AR", "CS", "ROLL", "HJ"]
        np.testing.assert_allclose(
            baseline["CorP (%)"], expected["CorP (%)"], equal_nan=True
        )
        diffs = pd.read_csv(report / f"table3_diffs_{name}.csv")
        assert set(diffs.estimator) == {*TABLE3_METHODS.values(), "HJ"}
        caption = (report / f"table3_{name}_caption.txt").read_text()
        assert "shared by all eight estimators" in caption
        assert "OHLC has the highest Pearson" in caption
        assert "OHLC" in (report / f"table3_{name}.tex").read_text()
    # The figures plot four methods but require the same eight-method sample.
    actual = pd.read_csv(report / "fig4_cross_sectional_corr.csv", index_col="month")
    shared = table3_sample(merged)
    expected = analysis.cross_sectional_corr(shared)
    assert list(actual.columns) == list(analysis.METHODS.values())
    np.testing.assert_allclose(actual.to_numpy(), expected.to_numpy())
    assert not np.allclose(actual.to_numpy(), analysis.cross_sectional_corr(merged))
    for name, sub in analysis.split_windows(shared).items():
        actual5 = pd.read_csv(report / f"fig5_size_decile_corr_{name}.csv", index_col=0)
        expected5 = analysis.decile_corr(sub.assign(
            size_decile=analysis.size_deciles(sub, analysis.last_observed_size(panel, *analysis.window_bounds(name)))
        ))
        assert list(actual5.columns) == list(analysis.METHODS.values())
        np.testing.assert_allclose(actual5.to_numpy(), expected5.to_numpy())
    broader = analysis.split_windows(merged)["paper_window"]
    broader = broader.assign(size_decile=analysis.size_deciles(
        broader, analysis.last_observed_size(broader)
    ))
    actual5 = pd.read_csv(report / "fig5_size_decile_corr_paper_window.csv", index_col=0)
    assert not np.allclose(actual5.to_numpy(), analysis.decile_corr(broader))


def test_figure4_minimum_stock_count_is_after_component_exclusion(
    tmp_path, monkeypatch, panel
):
    # Thirty core-valid stocks become 29 when a component is missing; that
    # month must disappear from Figure 4, while the later month remains.
    panel = panel.loc[panel.permno < 30].copy()
    panel.loc[panel.index[0], ["ohl", "common_sample_8"]] = [np.nan, False]
    data, out = tmp_path / "data", tmp_path / "output"
    (data / "crsp_taq").mkdir(parents=True)
    panel.to_parquet(data / "crsp_taq/panel.parquet")
    monkeypatch.setattr(analysis, "config", lambda k: {"DATA_DIR": data, "OUTPUT_DIR": out}[k])
    (data / "crsp_daily/clean").mkdir(parents=True, exist_ok=True)
    panel[["permno", "month", "market_cap"]].to_parquet(
        data / "crsp_daily/clean/monthly_size.parquet"
    )
    analysis.main()
    corr = pd.read_csv(out / "crsp_taq/fig4_cross_sectional_corr.csv")
    assert corr.month.tolist() == ["2022-01-31"]


def test_update_validator_uses_eight_method_subset(monkeypatch, panel):
    import validate_table3_update as update

    monkeypatch.setattr(update, "TAQ_BENCHMARK_START", pd.Timestamp("2021-12-01"))
    monkeypatch.setattr(update, "TAQ_BENCHMARK_END", pd.Timestamp("2022-01-31"))
    monkeypatch.setattr(update, "CRSP_CORE_END", pd.Timestamp("2022-01-31"))
    panel.loc[0, "chl"] = np.nan
    panel.loc[0, "common_sample_8"] = False
    tables = {
        w: analysis.window_table3(s, w)
        for w, s in analysis.split_windows(table3_sample(panel)).items()
    }
    taq = dict(
        crsp_coverage_pass=True, link_agreement_pass=True, median_hj_to_qs_pass=True
    )
    result = validate_update(panel, tables, taq)
    assert result["methods"] == list(TABLE3_METHODS.values())
    assert result["windows"]["paper_window"]["stock_months"] == 39
    tables["post_paper"] = tables["post_paper"].loc[
        tables["post_paper"].Estimator != "OHL"
    ]
    with pytest.raises(AssertionError):
        validate_update(panel, tables, taq)
