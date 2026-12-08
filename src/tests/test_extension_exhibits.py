"""
Tests for `extension.make_exhibits` and the report section it feeds.

Where the expected answers come from:

- the number formatters and the table builders are checked on small inputs
  whose LaTeX output is written out by hand below;
- `reports/extension.tex` is checked statically: every statistic in its prose
  must come from a macro (the rubric: "every statistic in the LaTeX document is
  generated automatically by the code"), so the test strips macros, paper
  references and math and requires that no digit is left;
- `dodo.py` must list exactly the files the module writes;
- the built exhibits (`doit extension_exhibits`) are checked against the
  experiment outputs they come from. Those tests skip when the files have not
  been built, as in CI.
"""

import importlib.util
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from extension import criteria
from extension import make_exhibits as mx
from settings import config
from simulations.paper_values import TABLE2_ESTIMATORS, TABLE2_PANEL_A

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports" / "extension.tex"
OUTPUT_DIR = Path(str(config("OUTPUT_DIR"))) / "extension"


# ---------------------------------------------------------------------------
# Number formatting (expected strings written by hand)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "x, decimals, expected",
    [
        (0.7634, 2, "0.76"),
        (-0.11, 2, "$-$0.11"),
        (-0.001, 2, "0.00"),  # no "-0.00"
        (49.46, 1, "49.5"),
    ],
)
def test_fmt(x, decimals, expected):
    assert mx.fmt(x, decimals) == expected


def test_percentages_and_integers():
    assert mx.pct(0.0763, 2) == "7.63"
    assert mx.pct(0.955, 1) == "95.5"
    assert mx.signed_pct(-0.06, 0) == "$-$6"
    assert mx.signed_pct(0.12, 0) == "$+$12"
    assert mx.integer(2000) == "2{,}000"
    assert mx.integer(10_000.0) == "10{,}000"
    assert mx.integer(390) == "390"
    assert mx.short(0.5) == "0.5"
    assert mx.short(2.0) == "2"
    assert mx.short(0.33) == "0.33"


def test_latex_scientific():
    assert mx.latex_scientific(0.0) == "0"
    assert mx.latex_scientific(1e-10) == r"$1.0\times 10^{-10}$"
    assert mx.latex_scientific(2.3e-16) == r"$2.3\times 10^{-16}$"


def test_one_requires_exactly_one_match():
    df = pd.DataFrame({"rho": [0.1, 0.2, 0.2], "estimator": ["EDGE", "EDGE", "AR"]})
    assert mx.one(df, rho=0.1)["estimator"] == "EDGE"
    # Floats are compared with a tolerance: 0.1 + 0.2 is not exactly 0.3.
    assert len(mx.select(pd.DataFrame({"rho": [0.1 + 0.2]}), rho=0.3)) == 1
    with pytest.raises(ValueError):
        mx.one(df, rho=0.2)
    with pytest.raises(ValueError):
        mx.one(df, rho=0.9)


# ---------------------------------------------------------------------------
# Table builders on hand-made inputs
# ---------------------------------------------------------------------------
def _paper_design_rows() -> pd.DataFrame:
    """e1p-like rows at rho = 0 and 390 trades: mean = 0.9 S, sd = 0.4 S."""
    rows = []
    for spread in (0.01, 0.03):
        for estimator in TABLE2_ESTIMATORS:
            rows.append(
                {"spread": spread, "trades": 390, "rho": 0.0, "estimator": estimator,
                 "mean": 0.9 * spread, "sd": 0.4 * spread}
            )
    # A row the table must ignore (another rho).
    rows.append({"spread": 0.01, "trades": 390, "rho": 0.5, "estimator": "EDGE",
                 "mean": 0.5, "sd": 0.5})
    return pd.DataFrame(rows)


def test_paper_design_table_sets_ours_next_to_the_paper():
    table = mx.table_paper_design(_paper_design_rows())
    assert list(table[""]) == list(TABLE2_ESTIMATORS)
    edge = table.set_index("").loc["EDGE"]
    assert edge[r"$S=1\%$ ours"] == "0.90 (0.40)"
    assert edge[r"$S=3\%$ ours"] == "2.70 (1.20)"
    assert edge[r"$S=1\%$ paper"] == "0.90 (0.42)"  # Table 2, Panel A
    roll = table.set_index("").loc["Roll"]
    assert roll[r"$S=3\%$ paper"] == "2.95 (1.83)"
    assert TABLE2_PANEL_A[0.03]["Roll"] == (2.95, 1.83)


def test_verdicts_table_counts_passes_and_lists_misses():
    verdicts = pd.DataFrame(
        [
            {"criterion": "rho_hat_median_bias", "experiment": "e1", "trades": 20,
             "rho": 0.8, "value": 0.0514, "passed": False},
            {"criterion": "rho_hat_median_bias", "experiment": "e1", "trades": 390,
             "rho": 0.8, "value": 0.004, "passed": True},
            {"criterion": "edge_vs_bidask", "experiment": "reference", "trades": np.nan,
             "rho": np.nan, "value": 0.0, "passed": True},
        ]
    )
    table = mx.table_verdicts(verdicts).set_index("Criterion")
    bias = table.loc[mx._CRITERION_TEXT["rho_hat_median_bias"][0]]
    assert bias["Passed"] == "1 of 2"
    assert bias["Cells that did not pass (statistic)"] == r"e1: 20 trades, $\rho=0.8$ (0.051)"
    bidask = table.loc[mx._CRITERION_TEXT["edge_vs_bidask"][0]]
    assert bidask["Passed"] == "1 of 1"
    assert bidask["Cells that did not pass (statistic)"] == "none"


def test_describe_cells_names_every_cell():
    def cell(trades, rho, ratio=0.67, n_bars=2000.0, prob=1.0):
        return {"trades": trades, "rho": rho, "spread_to_volatility": ratio,
                "n_bars": n_bars, "prob": prob}

    rows = pd.DataFrame(
        [
            cell(390, 0.8),
            cell(100, 0.6),
            cell(390, 0.7),
            cell(390, 0.3, ratio=2.0),
            cell(390, 0.3, ratio=2.0, n_bars=10000.0),
            cell(390, 0.5, prob=0.25),
        ]
    )
    base = {"base_ratio": 0.67, "base_bars": 2000.0}
    # Grouped by spread / volatility, then trades per bar, then probability.
    assert mx.describe_cells(rows, **base) == (
        r"$\rho=0.6$ with 100 trades per bar, "
        r"$\rho=0.5$ with 390 trades per bar, a minute trading with probability 0.25, "
        r"$\rho\in\{0.7, 0.8\}$ with 390 trades per bar and "
        r"$\rho=0.3$ with 390 trades per bar at $S/\sigma=2$ (2{,}000 and 10{,}000 bars)"
    )
    assert mx.describe_cells(rows.iloc[[1]], **base) == r"$\rho=0.6$ with 100 trades per bar"
    assert mx.describe_cells(rows.iloc[[]], **base) == "no cell"


def test_macro_names_must_be_letters():
    assert mx.MACRO_NAME.match("ExtEdgeRhoHalf")
    assert not mx.MACRO_NAME.match("ExtEdgeRho05")  # LaTeX names cannot hold digits
    assert not mx.MACRO_NAME.match("EdgeRhoHalf")  # every macro carries the prefix


def test_write_macros(tmp_path):
    path = tmp_path / "m.tex"
    mx.write_macros({"ExtA": "0.76", "ExtB": "2{,}000"}, path)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[-2:] == [r"\newcommand{\ExtA}{0.76}", r"\newcommand{\ExtB}{2{,}000}"]


# ---------------------------------------------------------------------------
# The report section: no hand-typed statistics
# ---------------------------------------------------------------------------
# References to the paper or to the agreed extension, not statistics.
_REFERENCES = [
    r"Assumptions?(\s|~)\d(--\d)?",
    r"Eqs?\.~\(\d+\)(--\(\d+\))?",
    r"Table~\d",
    r"Section~\d+(\.\d+)?",
    r"Appendix~A\.\d",
    r"Priority~\d",
]
_MATH = re.compile(r"\$[^$]*\$|\\\[.*?\\\]", re.DOTALL)


def _prose(tex: str) -> tuple[str, list[str]]:
    """The report's text with comments, commands with paths, references and
    math removed, and the list of math segments."""
    text = re.sub(r"(?<!\\)%.*", "", tex)
    text = re.sub(r"\\(input|includegraphics|label|ref)(\[[^\]]*\])?\{[^}]*\}", "", text)
    text = re.sub(r"\\resizebox\{[^}]*\}\{!\}", "", text)
    text = re.sub(r"\\Ext[A-Za-z]+", "", text)
    for pattern in _REFERENCES:
        text = re.sub(pattern, "", text)
    math = _MATH.findall(text)
    return _MATH.sub("", text), math


def test_report_prose_has_no_hand_typed_numbers():
    text, math = _prose(REPORT.read_text(encoding="utf-8"))
    leftover = sorted({m.group(0) for m in re.finditer(r"\S*\d\S*", text)})
    assert not leftover, f"numbers typed into reports/extension.tex: {leftover}"
    # Math may hold formula constants (1 - rho, x_1, S^2) but no decimals.
    decimals = [m for m in math if re.search(r"\d\.\d", m)]
    assert not decimals, f"decimal numbers typed into math: {decimals}"


def test_report_inputs_the_exhibits_it_needs():
    tex = REPORT.read_text(encoding="utf-8")
    used = set(re.findall(r"_output/extension/([\w.]+)", tex))
    built = {p.name for p in mx.exhibit_paths(OUTPUT_DIR) if p.suffix in {".pdf", ".tex"}}
    assert used == built, f"report uses {used - built}, never uses {built - used}"


# ---------------------------------------------------------------------------
# dodo.py lists exactly what the module writes
# ---------------------------------------------------------------------------
def test_dodo_targets_match_the_exhibits():
    spec = importlib.util.spec_from_file_location("dodo_for_test", ROOT / "dodo.py")
    dodo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dodo)
    assert list(dodo.EXTENSION_FIGURES) == list(mx.FIGURES)
    assert list(dodo.EXTENSION_TABLES) == list(mx.TABLES)
    targets = {Path(p).name for p in dodo.task_extension_exhibits()["targets"]}
    assert targets == {p.name for p in mx.exhibit_paths(OUTPUT_DIR)}


# ---------------------------------------------------------------------------
# Built exhibits (skip until `doit extension_exhibits` has run)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built_macros() -> dict[str, str]:
    path = OUTPUT_DIR / mx.MACROS_FILE
    if not path.exists():
        pytest.skip(f"{path.name} not built; run `doit extension_exhibits`")
    macros = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("%"):
            continue
        match = re.fullmatch(r"\\newcommand\{\\(Ext[A-Za-z]+)\}\{(.*)\}", line)
        assert match, f"malformed macro line: {line}"
        macros[match.group(1)] = match.group(2)
    return macros


def test_every_exhibit_is_built(built_macros):
    for path in mx.exhibit_paths(OUTPUT_DIR):
        assert path.exists() and path.stat().st_size > 0, path.name
    for name in mx.FIGURES:
        page = (OUTPUT_DIR / f"fig_{name}.html").read_text(encoding="utf-8")
        assert "<svg" in page and "</svg>" in page, name


def test_every_macro_the_report_uses_is_defined(built_macros):
    used = set(re.findall(r"\\(Ext[A-Za-z]+)", REPORT.read_text(encoding="utf-8")))
    missing = used - set(built_macros)
    assert not missing, f"undefined in {mx.MACROS_FILE}: {sorted(missing)}"
    assert all(value and value != "nan" for value in built_macros.values())


def test_every_generated_macro_is_used(built_macros):
    """build_macros writes only numbers the report cites, so none goes stale unseen."""
    used = set(re.findall(r"\\(Ext[A-Za-z]+)", REPORT.read_text(encoding="utf-8")))
    unused = set(built_macros) - used
    assert not unused, f"never used in reports/extension.tex: {sorted(unused)}"


def test_macros_match_the_current_results(built_macros):
    """The macro file is not stale: spot-check values against the parquet files."""
    e1 = pd.read_parquet(OUTPUT_DIR / "e1_order_splitting.parquet")
    edge = e1[(e1.trades == 390) & (e1.estimator == "EDGE") & np.isclose(e1.rho, 0.5)]
    assert built_macros["ExtEdgeRhoHalf"] == f"{100 * edge['mean'].iloc[0]:.2f}"
    assert built_macros["ExtPredRhoHalf"] == (
        f"{100 * np.sqrt(edge['mean_predicted_s2'].iloc[0]):.2f}"
    )
    verdicts = pd.read_parquet(OUTPUT_DIR / "criteria_verdicts.parquet")
    pred = verdicts[verdicts.criterion == "prediction_order_splitting"]
    assert built_macros["ExtPredPass"] == str(int(pred["passed"].sum()))
    assert built_macros["ExtPredTotal"] == str(len(pred))
    # The rho_hat table's caption cites rows that the table has.
    rho = e1[(e1.trades == 390) & (e1.estimator == "rho_hat")]
    low = rho[np.isclose(rho.rho, mx.TABLE_REJECT_LOW_RHO)]["reject_rate"].iloc[0]
    assert mx.TABLE_REJECT_LOW_RHO in mx.TABLE_RHOS and mx.TABLE_REJECT_HIGH_RHO in mx.TABLE_RHOS
    assert built_macros["ExtRejectTabRhoLow"] == f"{100 * low:.1f}"


def test_the_reports_thin_edge_claim_holds(built_macros):
    """The report says, in words, that the prediction and the median bias miss
    only at the thin edge of the region (its fewest trades per bar), and that
    coverage falls below its band only there too. Check that on the verdicts,
    so that a rerun which moves a miss elsewhere fails here rather than leaving
    the sentence silently wrong."""
    edge = criteria.APPLICABLE_REGION["min_trades_per_bar"]
    assert criteria.PREDICTION_CHECK_REGION["min_trades_per_bar"] == edge
    verdicts = pd.read_parquet(OUTPUT_DIR / "criteria_verdicts.parquet")
    failed = verdicts[~verdicts["passed"].astype(bool)]
    accuracy = failed[failed.criterion.isin(["prediction_order_splitting", "rho_hat_median_bias"])]
    coverage = failed[failed.criterion == "rho_hat_coverage"]
    under = coverage[coverage.value < coverage.threshold_low]
    thin = pd.concat([accuracy, under])
    assert not accuracy.empty, "the report describes misses that no longer exist"
    assert (thin.trades == edge).all(), thin[["criterion", "trades", "rho", "value"]]
