"""Guard the update against missing months, stale exhibits and false conclusions."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

from doit.cmd_base import ModuleTaskLoader
from doit.doit_cmd import DoitMain
import pandas as pd
import pytest

from analyze_crsp_taq import split_windows, window_table3
import validate_table3_update as update


@pytest.fixture
def panel():
    """Two securities in every benchmark month; values are synthetic proportions."""
    months = pd.date_range("2003-10-31", "2024-12-31", freq="ME")
    rows = []
    for i, month in enumerate(months):
        for permno in [1, 2]:
            spread = 0.001 + permno * 0.001 + (i % 7) * 0.0001
            rows.append(
                dict(
                    permno=permno,
                    month=month,
                    hj=spread,
                    edge=spread * 1.1,
                    ar=spread * 1.2,
                    cs=spread * 1.3,
                    roll=spread * 1.4,
                    ohl=spread * 1.1, chl=spread * 1.2,
                    ohlc=spread * 1.05, chlo=spread * 1.15,
                    common_sample_8=True,
                )
            )
    return pd.DataFrame(rows)


def tables(panel):
    """Use the same window outputs as the production report."""
    return {
        name: window_table3(sub, name) for name, sub in split_windows(panel).items()
    }


def passed_taq():
    """Represent the three independently specified upstream data checks."""
    return dict(
        crsp_coverage_pass=True, link_agreement_pass=True, median_hj_to_qs_pass=True
    )


def test_saved_update_round_trip_and_completion_marker(panel, tmp_path, monkeypatch):
    """Exercise the entry point with real CSV/Parquet I/O in isolated directories."""
    data, out = tmp_path / "data", tmp_path / "out"
    (data / "crsp_taq").mkdir(parents=True)
    panel.to_parquet(data / "crsp_taq/panel.parquet")
    for folder in ["crsp_taq", "taq", "crsp_monthly"]:
        (out / folder).mkdir(parents=True)
    for name, table in tables(panel).items():
        table.to_csv(out / f"crsp_taq/table3_{name}.csv", index=False)
    (out / "taq/validation.json").write_text(json.dumps(passed_taq()))
    monthly = out / "crsp_monthly/validation.json"
    monthly.write_text(json.dumps({"failures": []}))
    monkeypatch.setattr(
        update, "config", lambda key: {"DATA_DIR": data, "OUTPUT_DIR": out}[key]
    )
    update.main()
    marker = out / "crsp_taq/update_validation.json"
    result = json.loads(marker.read_text())
    assert result["passed"]
    assert result["windows"]["post_paper"] == {
        "months": 36,
        "stock_months": 72,
        "first_month": "2022-01-31",
        "last_month": "2024-12-31",
    }
    assert (
        "January 2022 through December 2024"
        in (out / "crsp_taq/update_caption.txt").read_text()
    )
    monthly.write_text(json.dumps({"failures": ["bad partition"]}))
    with pytest.raises(ValueError, match="Monthly CRSP validation"):
        update.main()
    assert not marker.exists()
    assert not (out / "crsp_taq/update_caption.txt").exists()


@pytest.mark.parametrize("missing", ["2022-01-31", "2023-06-30", "2024-12-31"])
def test_missing_update_month_fails_even_with_consistent_tables(panel, missing):
    shortened = panel.loc[panel.month != missing]
    with pytest.raises(ValueError, match="missing months"):
        update.validate_update(shortened, tables(shortened), passed_taq())


def test_old_paper_only_panel_cannot_pass_update(panel):
    old = panel.loc[panel.month <= "2021-12-31"]
    with pytest.raises(ValueError, match="Incomplete extended"):
        update.validate_update(old, tables(old), passed_taq())


def test_stale_table_and_failed_taq_validation_are_rejected(panel):
    stale = tables(panel)
    stale["post_paper"].loc[0, "CorP (%)"] -= 1
    with pytest.raises(AssertionError, match="Table 3 post_paper"):
        update.validate_update(panel, stale, passed_taq())
    failed = {**passed_taq(), "link_agreement_pass": False}
    with pytest.raises(ValueError, match="link_agreement_pass"):
        update.validate_update(panel, tables(panel), failed)


def test_update_rows_do_not_change_paper_window_values(panel):
    expected = tables(panel)["paper_window"]
    changed = panel.copy()
    changed.loc[changed.month > "2021-12-31", ["edge", "ar", "cs", "roll", "hj"]] *= 2
    pd.testing.assert_frame_equal(tables(changed)["paper_window"], expected)


def test_conclusion_reports_a_competitor_winning_and_ties(panel):
    table = tables(panel)["post_paper"]
    table.loc[table.Estimator != "HJ", ["CorP (%)", "CorS (%)"]] = 40.0
    table.loc[table.Estimator == "CS", ["CorP (%)", "CorS (%)"]] = 90.0
    table.loc[table.Estimator != "HJ", ["MAPE (%)", "RMSE"]] = 5.0
    table.loc[table.Estimator.isin(["CS", "AR"]), ["MAPE (%)", "RMSE"]] = 1.0
    caption = update.update_caption(table)
    assert "EDGE retains a lead or tie on 0 of the four" in caption
    assert "Pearson correlation: CS" in caption
    assert "Spearman correlation: CS" in caption
    assert "log-spread RMSE: AR/CS" in caption


@pytest.mark.parametrize("edge_leads", [0, 2, 4])
def test_conclusion_uses_all_only_when_edge_leads_every_metric(panel, edge_leads):
    table = tables(panel)["post_paper"]
    metrics = ["CorP (%)", "CorS (%)", "MAPE (%)", "RMSE"]
    table.loc[table.Estimator != "HJ", metrics] = 50.0
    for i, metric in enumerate(metrics):
        # EDGE ties every retained metric; CS wins the remaining ones.
        if i >= edge_leads:
            table.loc[table.Estimator == "CS", metric] = 90.0 if i < 2 else 1.0
    phrase = "all four" if edge_leads == 4 else f"{edge_leads} of the four"
    assert f"on {phrase} comparison criteria" in update.update_caption(table)


def test_update_validator_import_does_not_require_wrds_pull_module():
    """Guard both direct and transitive imports through analyze_crsp_taq."""
    src = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-c", (
            "import sys; sys.path.insert(0, sys.argv[1]); "
            "sys.modules['psycopg2'] = None; "
            "sys.modules['pull_crsp_daily'] = None; "
            "import validate_table3_update"
        ), str(src)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr


def test_update_task_builds_and_gates_the_real_dependency_graph(tmp_path, monkeypatch):
    """Use actual task dependencies/targets; replace expensive actions only."""
    repo = Path(__file__).resolve().parents[2]
    monkeypatch.chdir(repo)
    spec = importlib.util.spec_from_file_location("update_dodo", repo / "dodo.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.DATA_DIR = tmp_path / "data"
    module.OUTPUT_DIR = tmp_path / "output"
    module.TAQ_RAW = module.DATA_DIR / "taq/raw"
    module.CRSP_MONTHLY_DIR = module.DATA_DIR / "crsp_daily/monthly"
    executed = []

    def instrument(name, definition):
        def produce():
            assert all(Path(p).exists() for p in definition["file_dep"])
            executed.append(name)
            for path in map(Path, definition["targets"]):
                assert path.is_relative_to(tmp_path)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)

        return {**definition, "actions": [produce]}

    pull = next(module.task_pull())
    assert pull["actions"][0][-2:] == ["--source", "legacy"]
    assert module.DATA_DIR / "crsp_daily/raw/daily_2024.parquet" in pull["targets"]
    for definition in [module.task_crsp_taq_report(), module.task_table3_update()]:
        assert "src/report_io.py" in definition["file_dep"]
    for name in ["crsp_taq_panel", "taq_validation", "crsp_taq_report", "table3_update"]:
        assert "src/empirical_sample.py" in getattr(module, "task_" + name)()["file_dep"]

    def task_pull():
        yield instrument("pull:crsp_daily", pull)

    namespace = {
        "DOIT_CONFIG": {"backend": "json", "dep_file": str(tmp_path / "doit.json")},
        "task_pull": task_pull,
    }
    for name in [
        "clean_crsp_daily",
        "crsp_monthly",
        "validate_crsp_monthly",
        "pull_taq",
        "taq_benchmark",
        "crsp_taq_panel",
        "taq_validation",
        "crsp_taq_report",
        "table3_update",
    ]:
        definition = instrument(name, getattr(module, "task_" + name)())
        namespace["task_" + name] = lambda task=definition: dict(task)

    def run():
        return DoitMain(ModuleTaskLoader(namespace)).run(["table3_update"])

    assert run() == 0
    assert executed[-1] == "table3_update"
    assert {"validate_crsp_monthly", "taq_validation", "crsp_taq_report"} <= set(
        executed
    )
    executed.clear()
    assert run() == 0 and executed == []
    (module.OUTPUT_DIR / "taq/validation.json").write_text("changed")
    assert run() == 0 and executed == ["table3_update"]
