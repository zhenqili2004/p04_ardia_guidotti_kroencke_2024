"""Report safeguards: escaped captions, data-driven conclusions and dependencies."""

import json
from pathlib import Path

import pandas as pd
import pytest

from build_replication_report import ROOT, assemble_report, empirical_exhibits, report_inputs
from report_empirical import (
    METHODS, PANELS, WINDOWS, caption_latex, empirical_macros, table, update_assessment,
)
from report_comparisons import comparison_errors, empirical_comparisons, simulation_comparisons
from simulations.paper_values import TABLE2_PANEL_A, TABLE2_PANEL_B


@pytest.fixture
def report_outputs(tmp_path):
    """Small synthetic aggregate outputs; no licensed data or external services."""
    for path in report_inputs(tmp_path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("synthetic fixture")
    report = tmp_path / "crsp_taq"
    for window in WINDOWS:
        rows = []
        for i, method in enumerate([*METHODS, "HJ"]):
            # HJ must not be included when ranking candidate estimators.
            rows.append({"Estimator": method, "N": 12, "Mean (%)": 1, "Med (%)": 1,
                         "Sd (%)": 1, "CorP (%)": 80 - i, "CorS (%)": 80 - i,
                         "MAPE (%)": 2 + i, "RMSE": 2 + i, "FNPE (%)": 0,
                         "sample_start": "2022-01-31", "sample_end": "2022-02-28"})
        rows[-1].update({"CorP (%)": 100, "CorS (%)": 100, "MAPE (%)": 0, "RMSE": 0})
        pd.DataFrame(rows).to_csv(report / f"table3_{window}.csv", index=False)
        for panel, (_, group) in PANELS.items():
            rows = [{group: str(i), **dict.fromkeys(METHODS, 30.0)} for i in range(4)]
            rows[0]["EDGE"] = 50.0  # outright win
            rows[1]["EDGE"] = rows[1]["CS"] = 50.0  # tie
            rows[2]["CS"] = 60.0  # exception
            rows[3]["EDGE"] = float("nan")  # undefined group is not a loss
            pd.DataFrame(rows).to_csv(report / f"table4_panel_{panel}_{window}.csv", index=False)
        pd.DataFrame({"panel": list("abcde"), "excluded_stock_months": [0] * 5}).to_csv(
            report / f"table4_sample_counts_{window}.csv", index=False)
    json_files = {
        "crsp_monthly/summary.json": {"months": 20, "baseline_common_8": 12,
                                      "invalid_factor_months": 2, "months_with_gaps": 3},
        "crsp_monthly/validation.json": {"months": 2, "failures": []},
        "taq/validation.json": {"crsp_coverage": .96, "link_agreement": .995,
                                "median_hj_to_qs": .7, "crsp_coverage_pass": True,
                                "link_agreement_pass": True, "median_hj_to_qs_pass": True,
                                "link_coverage_of_our_matches": .6, "share_hj_above_qs": .1,
                                "thresholds": {"min_coverage": .95, "min_link_agreement": .99,
                                               "max_median_hj_to_qs": 1}},
        "crsp_taq/update_validation.json": {"passed": True, "windows": {
            w: {"first_month": "2022-01-31", "last_month": "2022-02-28",
                "months": 2, "stock_months": 12} for w in WINDOWS}},
        "crsp_taq/summary.json": {w: {"permnos": 6} for w in WINDOWS},
        "crsp_taq/table4_validation.json": {"passed": True, "windows": {
            "paper_window": {"existing_pin_failures": 1}}},
    }
    for name, data in json_files.items():
        (tmp_path / name).write_text(json.dumps(data))
    csv_files = {
        "taq/validation_table.csv": {"year": [2022], "crsp": [20], "with_hj": [19],
            "crsp_coverage_%": [95], "our_matches": [50], "link_agreement_%": [100],
            "link_coverage_%": [60]},
        "crsp_taq/sample_counts.csv": {"step": list("abcde"),
            "stock_months": [20, 18, 16, 12, 12], "dropped": [0, 2, 2, 4, 0]},
        "crsp_monthly/estimator_coverage.csv": {"variant": ["adjusted_within"],
            "method": ["edge"], "eligible": [20], "available": [18], "zero": [2],
            "available_fraction": [.9], "zero_fraction_of_available": [2 / 18]},
        "crsp_monthly/sensitivity_comparison.csv": {"comparison": ["raw"], "method": ["edge"],
            "paired_months": [12], "median_absolute_difference_bps": [0],
            "p95_absolute_difference_bps": [1], "max_absolute_difference_bps": [5],
            "fraction_changed": [.25]},
        "crsp_taq/table4_diffs_paper_window.csv": {"group": ["2010-2015"], "estimator": ["ROLL"],
            "ours": [40], "paper": [50], "difference_pp": [-10], "tolerance_pp": [3]},
        "simulations/mc_bias_rmse.csv": {"prob": [.1], "estimator": ["EDGE"],
            "n_trials": [20], "bias": [.001], "rmse": [.002]},
    }
    for name, data in csv_files.items():
        pd.DataFrame(data).to_csv(tmp_path / name, index=False)
    simulation = []
    for panel, refs in (("A", TABLE2_PANEL_A), ("B", TABLE2_PANEL_B)):
        for method, (mean, sd) in refs[.01].items():
            simulation.append({"panel": panel, "spread": .01, "estimator": method,
                               "mean": 1.1 * mean, "sd": .9 * sd})
    pd.DataFrame(simulation).to_csv(tmp_path / "simulations/table2.csv", index=False)
    diffs = []
    for method in METHODS:
        for metric in ("N", "CorP (%)", "CorS (%)", "MAPE (%)", "RMSE"):
            diffs.append({"estimator": method, "metric": metric, "ours": 12, "paper": 24})
    pd.DataFrame(diffs).to_csv(report / "table3_diffs_paper_window.csv", index=False)
    return tmp_path


def test_update_conclusion_changes_with_results(report_outputs):
    """Exclude HJ, count ties, omit undefined groups and retain losing subgroups."""
    text = update_assessment(report_outputs)
    assert "4 of 4" in text
    assert "survives this update" in text
    assert "2 / 3" in text
    assert "CS at 60.00\\% versus EDGE at 30.00\\%" in text
    csv = report_outputs / "crsp_taq/table3_post_paper.csv"
    frame = pd.read_csv(csv)
    frame.loc[frame.Estimator.eq("CS"), "CorP (%)"] = 95
    frame.to_csv(csv, index=False)
    text = update_assessment(report_outputs)
    assert "3 of 4" in text
    assert "does not preserve" in text
    assert "survives this update" not in text


def test_macros_preserve_validation_scope_and_failures(report_outputs):
    """Partial link coverage and numerical failures must not become an all-clear."""
    text = empirical_macros(report_outputs)
    assert r"\ReportLinkCoverage}{60.00}" in text
    assert r"\ReportPinFailures}{1}" in text
    path = report_outputs / "crsp_taq/update_validation.json"
    data = json.loads(path.read_text())
    data["passed"] = False
    data["windows"]["post_paper"]["stock_months"] = 999
    path.write_text(json.dumps(data))
    text = empirical_macros(report_outputs)
    assert r"\ReportUpdateStatus}{fails}" in text
    assert r"\ReportPostCount}{999}" in text


def test_assembly_declares_all_evidence_reads(report_outputs, monkeypatch):
    """An input omitted from doit would allow a stale report after evidence changed."""
    reads = set()
    original_text, original_csv = Path.read_text, pd.read_csv

    def read_text(path, *args, **kwargs):
        reads.add(path.resolve())
        return original_text(path, *args, **kwargs)

    def read_csv(path, *args, **kwargs):
        reads.add(Path(path).resolve())
        return original_csv(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)
    monkeypatch.setattr(pd, "read_csv", read_csv)
    stage = assemble_report(report_outputs)
    evidence_reads = {p for p in reads if p.is_relative_to(report_outputs)}
    assert evidence_reads <= set(report_inputs(report_outputs))
    assert (stage / "update_assessment.tex").is_file()
    assert (stage / "captions/crsp_taq/table3_paper_window_caption.tex").is_file()
    # Partial outputs must stop assembly, rather than produce a convincing incomplete PDF.
    (report_outputs / "taq/validation.json").unlink()
    with pytest.raises(FileNotFoundError, match=r"taq[\\/]validation\.json"):
        assemble_report(report_outputs)


def test_comparison_units_and_zero_reference():
    """A two-point gap from 10 to 12 is a 20 percent relative error, not two percent."""
    assert comparison_errors(12, 10) == (2, 20)
    assert comparison_errors(8, 10) == (2, 20)
    error, relative = comparison_errors(2, 0)
    assert error == 2 and pd.isna(relative)


def test_comparisons_show_benchmarks_and_denominators(report_outputs):
    sim = simulation_comparisons(report_outputs)
    assert "true spread 1.00\\%" in sim
    assert "0.99" in sim and "0.90" in sim and "10.00" in sim
    assert "all 16 mean and 16 standard-deviation comparisons" in sim
    empirical = empirical_comparisons(report_outputs)
    assert "12 stock-months" in empirical and "24 cover May 1993" in empirical
    assert "50.00" in empirical  # |12 - 24| / 24 * 100
    assert "not like-for-like" in empirical


def test_formatting_keeps_math_safe_and_does_not_enlarge_tables():
    caption = caption_latex("5% & MAPE = mean |log S_hat - log HJ| / |log HJ|")
    assert r"5\% \&" in caption
    assert r"\mathrm{MAPE}=100" in caption and r"\widehat S" in caption
    content = table(pd.DataFrame({"N": [1040585], "Year": [2024]}), "count", "tab:test")
    assert "1,040,585" in content and "2,024" not in content
    assert r"\ReportTable{" in content and "resizebox" not in content


def test_references_resolve_and_windows_do_not_interleave(report_outputs):
    """References must identify report exhibits, and a window must flush before the next."""
    import re

    stage = assemble_report(report_outputs)
    content = "\n".join(p.read_text() for p in stage.glob("*.tex"))
    labels = set(re.findall(r"\\label\{([^}]+)\}", content))
    refs = set(re.findall(r"\\ref\{([^}]+)\}", content))
    # The existing generated Part A table is an external input, not a staged section.
    assert refs - labels <= {"tab:table2_reproduction"}
    empirical = empirical_exhibits(report_outputs)
    assert empirical.index("fig:empirical-fig5}") < empirical.index("tab:table3-extended}")
    assert empirical.index("fig:empirical-fig5_extended}") < empirical.index("tab:table3-post_paper}")
    assert empirical.count(r"\clearpage") == 7
    assert "Reproduction of the paper's Table 3" in empirical
    assert "report_io" in (ROOT / "src/report_empirical.py").read_text()
