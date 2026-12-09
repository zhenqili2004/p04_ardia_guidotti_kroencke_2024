r"""
Tests for `simulations.make_macros` and the report section it feeds.

Where the expected answers come from:

- `reports/simulations.tex` is checked statically: every statistic in its
  prose must come from a macro, so the test strips macros, paper references
  and math and requires that no digit is left;
- every macro the report cites must be defined in the generated
  `simulations_macros.tex`, and every generated macro must be cited by the
  report (so no entry goes stale unseen);
- the prose claims that Jimmy's review of #30 flagged (direction of EDGE's
  bias at Panel A $S=0.5\%$; "roughly double" at $S=1\%$; EDGE below GMM
  everywhere) are each pinned by a dedicated test against the current CSVs,
  so a future rerun that moves a claim fails here rather than leaving the
  sentence silently wrong.

The built-exhibit tests skip when `doit table2 figure3 simulations_macros`
has not run (as on a fresh checkout in CI).
"""

import importlib.util
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from settings import config
from simulations import make_macros as mm

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports" / "simulations.tex"
OUTPUT_DIR = Path(str(config("OUTPUT_DIR"))) / "simulations"

# The report's four macro prefixes. Keep them in one place so the three
# prose/macro tests below can share the same regex.
_MACRO_PREFIXES = ("Sim", "TableTwo", "FigureThree", "FigureTwo")
_MACRO_RE = re.compile(r"\\((?:Sim|TableTwo|FigureThree|FigureTwo)[A-Za-z]+)")


# ---------------------------------------------------------------------------
# build_macros: numeric sanity on tiny hand-made inputs
# ---------------------------------------------------------------------------
def _table2_rows() -> pd.DataFrame:
    """Hand-made Table 2 frame covering just the cells build_macros reads."""
    rows = []
    for panel in ("A", "B"):
        for spread in (0.005, 0.01, 0.03, 0.05, 0.08):
            for estimator in ("EDGE", "Roll", "CS"):
                rows.append(
                    {"panel": panel, "spread": spread, "estimator": estimator,
                     "mean": 100 * spread, "sd": 0.5, "n_valid": 2000,
                     "n_trials": 2000, "seed": 2024}
                )
    # Override the headline cells so the test can tell them apart from the
    # defaults: EDGE Panel A S=0.5% is 0.43 (below the 0.5 true), Roll is
    # 1.49, CS Panel B S=0.5% is 0.02.
    table = pd.DataFrame(rows)
    table.loc[(table.panel == "A") & (table.estimator == "EDGE") & (table.spread == 0.005), "mean"] = 0.43
    table.loc[(table.panel == "A") & (table.estimator == "EDGE") & (table.spread == 0.08), "mean"] = 7.83
    table.loc[(table.panel == "A") & (table.estimator == "Roll") & (table.spread == 0.005), "mean"] = 1.49
    table.loc[(table.panel == "B") & (table.estimator == "CS") & (table.spread == 0.005), "mean"] = 0.02
    return table


def _figure3_rows(gmm_crossing: bool = True) -> pd.DataFrame:
    """Hand-made Figure 3 frame with a GMM crossing (unless disabled)."""
    spreads = [round(x, 4) for x in np.arange(0.005, 0.085, 0.005)]
    rows = []
    for s in spreads:
        for name in ("EDGE", "AR", "OHL", "OHLC", "GMM", "CS", "CHL", "CHLO"):
            # Baseline sd grows linearly with spread; EDGE is the lowest DGE
            # everywhere; GMM sits above EDGE at the ends and dips below in
            # the middle so `_gmm_crossing` has something to find.
            if name == "EDGE":
                sd = 0.4 + 2 * s
            elif name == "GMM":
                if gmm_crossing and 0.025 <= s <= 0.045:
                    sd = 0.4 + 2 * s - 0.02
                else:
                    sd = 0.4 + 2 * s + 0.1
            else:
                sd = 0.6 + 4 * s  # higher than EDGE at every spread
            rows.append(
                {"spread": s, "estimator": name, "mean": 100 * s, "sd": sd,
                 "n_valid": 2000, "n_trials": 2000, "seed": 2024}
            )
    return pd.DataFrame(rows)


def test_signed_pct_formats_match_extension_make_exhibits():
    """Minus/plus signs are LaTeX-encoded, zero prints as plain '0.00'."""
    assert mm._signed_pct(-0.07) == "$-$0.07"
    assert mm._signed_pct(0.99) == "$+$0.99"
    assert mm._signed_pct(0.0) == "0.00"
    assert mm._signed_pct(-0.001) == "0.00"  # no $-$0.00
    # Python round() uses banker's rounding; pick a value that doesn't land
    # on the half-way point so the test isn't tied to that convention.
    assert mm._signed_pct(1.236, decimals=3) == "$+$1.236"


def test_gmm_crossing_finds_the_middle_range():
    low, high, shortfall = mm._gmm_crossing(_figure3_rows(gmm_crossing=True))
    assert low == pytest.approx(0.025)
    assert high == pytest.approx(0.045)
    assert shortfall > 0  # GMM is below EDGE by a positive amount


def test_gmm_crossing_raises_when_gmm_is_never_below():
    with pytest.raises(AssertionError, match="GMM never dips below EDGE"):
        mm._gmm_crossing(_figure3_rows(gmm_crossing=False))


def _figure2_rows() -> pd.DataFrame:
    """Hand-made Figure 2 frame covering the cells build_macros reads.

    Shaped to match the paper-aligned claims the macros encode:
    - EDGE is near the truth at every frequency (within 0.05pp);
    - CS is floored to zero through 15 trades/day, then rises;
    - AR matches the paper's ~0.31% at 1 trade/day.
    """
    from simulations.figure2 import (  # noqa: PLC0415  (test-local)
        ESTIMATOR_CONVENTIONS,
        FIGURE2_BARS_DEFAULT,
        FIGURE2_ESTIMATORS,
        FIGURE2_PROBS,
        FIGURE2_SPREAD,
        FIGURE2_TRADES_PER_DAY,
    )
    # Hand-built CS pattern: zero through 15 trades/day, rising afterwards.
    cs_by_tpd = {
        1: 0.0, 2: 0.0, 3: 0.0, 5: 0.0, 7: 0.0, 10: 0.0, 15: 0.0,
        25: 0.0019, 50: 0.0048, 100: 0.0070, 200: 0.0088, 390: 0.0101,
    }
    rows = []
    for tpd, prob in zip(FIGURE2_TRADES_PER_DAY, FIGURE2_PROBS):
        for name in FIGURE2_ESTIMATORS:
            if name == "EDGE":
                # Near the truth at every frequency (max abs err ~ 0.03pp).
                est = FIGURE2_SPREAD + 0.0003
            elif name == "AR":
                # Paper: ~0.31% at 1 trade/day, converges to 1% at the dense end.
                est = 0.0031 if tpd == 1 else FIGURE2_SPREAD
            elif name == "CS":
                est = cs_by_tpd[tpd]
            else:  # Roll: an unbiased baseline for the hand frame
                est = FIGURE2_SPREAD
            rows.append({
                "prob": prob, "trades_per_day": tpd, "slots_per_day": 390,
                "estimator": name, "convention": ESTIMATOR_CONVENTIONS[name],
                "estimate": est, "true_spread": FIGURE2_SPREAD,
                "bias_pct": (est - FIGURE2_SPREAD) * 100,
                "n_bars": FIGURE2_BARS_DEFAULT, "seed": 2024,
            })
    return pd.DataFrame(rows)


def test_build_macros_covers_the_three_claims_jimmy_checked():
    """The three review-flagged macros exist and have signs matching the data."""
    macros = mm.build_macros(_table2_rows(), _figure3_rows(), _figure2_rows())
    # Direction: EDGE at Panel A S=0.5% is 0.43, true is 0.50, so below.
    assert macros["TableTwoEdgeOffALowPct"] == "$-$0.07"
    # Direction: Roll at Panel A S=0.5% is 1.49, true is 0.50, so well above.
    assert macros["TableTwoRollOffALowPct"] == "$+$0.99"
    # Ratios are decimals, not "roughly double".
    assert re.fullmatch(r"\d+\.\d{2}", macros["FigureThreeOhlOverEdgeAtOnePct"])
    assert re.fullmatch(r"\d+\.\d{2}", macros["FigureThreeGmmOverEdgeAtOnePct"])
    # Crossing range: bounds are percent-formatted, endpoints inside the
    # Figure 3 grid, and start <= end.
    low = float(macros["FigureThreeGmmBelowEdgeStartPct"])
    high = float(macros["FigureThreeGmmBelowEdgeEndPct"])
    assert 0.5 <= low <= high <= 8.0
    assert float(macros["FigureThreeGmmMaxShortfallPct"]) > 0


def test_write_macros_rewrites_the_file_and_marks_it_generated(tmp_path):
    path = tmp_path / "m.tex"
    mm.write_macros({"SimA": "0.76", "TableTwoB": "2{,}000"}, path)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("%")  # autogen marker
    assert lines[-2:] == [
        r"\newcommand{\SimA}{0.76}", r"\newcommand{\TableTwoB}{2{,}000}"
    ]


# ---------------------------------------------------------------------------
# The report section: no hand-typed statistics
# ---------------------------------------------------------------------------
# References to the paper, estimators or the report's own figures/tables.
# These leave digits in the prose that are not statistics; strip them before
# the "no digit" check.
_REFERENCES = [
    r"Table~\\ref\{tab:[^}]+\}",
    r"Figure~\\ref\{fig:[^}]+\}",
    r"Table \d",            # "Table 2" in subsection titles
    r"Figure \d",           # "Figure 3" in subsection titles
    r"Eq\.\s*~?\s*\(\d+\)",  # "Eq. (22)", "Eq.~(26)", "Eq. (22)"
    r"Eq\. \d+",             # "Eq. 26" (prose variant)
    r"p\. \d+",             # "p. 7" page reference
    # Citations anchored to the author name (not bare years) so a hand-typed
    # count like "2000 months" stays visible to the digit check. Covers both
    # the first-use full form "Ardia, Guidotti and Kroencke (2024)" and the
    # subsequent-use "Ardia et al. 2024" form.
    r"(Ardia, Guidotti and Kroencke|Ardia et al\.)\s*\(?20\d{2}\)?",
    r"paper_values",        # module name with underscore and digit
    r"monte_carlo\.py",     # module reference
    r"src/simulations/[\w\.]+", # file path reference
]
_MATH = re.compile(r"\$[^$]*\$|\\\[.*?\\\]", re.DOTALL)


def _prose(tex: str) -> tuple[str, list[str]]:
    """The report's prose with comments, path commands, section labels,
    references, macros and math removed; returned with the math list so a
    separate check can forbid decimal numbers inside math."""
    text = re.sub(r"(?<!\\)%.*", "", tex)
    text = re.sub(
        r"\\(input|includegraphics|label|ref|cite)(\[[^\]]*\])?\{[^}]*\}", "", text
    )
    text = _MACRO_RE.sub("", text)
    for pattern in _REFERENCES:
        text = re.sub(pattern, "", text)
    math = _MATH.findall(text)
    return _MATH.sub("", text), math


def test_report_prose_has_no_hand_typed_numbers():
    text, math = _prose(REPORT.read_text(encoding="utf-8"))
    leftover = sorted({m.group(0) for m in re.finditer(r"\S*\d\S*", text)})
    assert not leftover, f"numbers typed into reports/simulations.tex: {leftover}"
    # Math may hold formula constants ($x_1$, $S^2$, $S = 1\%$) but no decimals.
    decimals = [m for m in math if re.search(r"\d\.\d", m)]
    assert not decimals, f"decimal numbers typed into math: {decimals}"


def test_report_inputs_and_includes_the_expected_exhibits():
    tex = REPORT.read_text(encoding="utf-8")
    used = set(re.findall(r"_output/simulations/([\w.]+)", tex))
    expected = {"simulations_macros.tex", "table2.tex", "figure3.pdf", "figure2.pdf"}
    assert used == expected, f"report uses {used}, expected {expected}"


# ---------------------------------------------------------------------------
# dodo.py lists exactly what make_macros writes
# ---------------------------------------------------------------------------
def test_dodo_simulations_macros_task_targets_the_macros_file():
    spec = importlib.util.spec_from_file_location("dodo_for_test", ROOT / "dodo.py")
    dodo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dodo)
    task = dodo.task_simulations_macros()
    targets = {Path(p).name for p in task["targets"]}
    assert targets == {mm.MACROS_FILE}


# ---------------------------------------------------------------------------
# Built exhibits (skip until `doit table2 figure3 simulations_macros` has run)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built_macros() -> dict[str, str]:
    path = OUTPUT_DIR / mm.MACROS_FILE
    if not path.exists():
        pytest.skip(f"{path.name} not built; run `doit simulations_macros`")
    macros = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("%"):
            continue
        match = re.fullmatch(
            rf"\\newcommand\{{\\((?:{'|'.join(_MACRO_PREFIXES)})[A-Za-z]+)\}}\{{(.*)\}}",
            line,
        )
        assert match, f"malformed macro line: {line}"
        macros[match.group(1)] = match.group(2)
    return macros


def test_every_macro_the_report_uses_is_defined(built_macros):
    used = set(_MACRO_RE.findall(REPORT.read_text(encoding="utf-8")))
    missing = used - set(built_macros)
    assert not missing, f"undefined in {mm.MACROS_FILE}: {sorted(missing)}"
    assert all(value and value != "nan" for value in built_macros.values())


def test_every_generated_macro_is_used(built_macros):
    """build_macros writes only numbers the report cites, so none goes stale unseen."""
    used = set(_MACRO_RE.findall(REPORT.read_text(encoding="utf-8")))
    unused = set(built_macros) - used
    assert not unused, f"never used in reports/simulations.tex: {sorted(unused)}"


def test_macros_match_the_current_results(built_macros):
    """The macro file is not stale: spot-check against table2.csv and figure3.csv."""
    table2 = pd.read_csv(OUTPUT_DIR / "table2.csv")
    figure3 = pd.read_csv(OUTPUT_DIR / "figure3.csv")
    edge_low = table2[
        (table2.panel == "A") & (table2.estimator == "EDGE") & (table2.spread == 0.005)
    ]["mean"].iloc[0]
    assert built_macros["TableTwoEdgeMeanALow"] == f"{edge_low:.2f}"
    edge_sd_1pct = figure3[
        (figure3.estimator == "EDGE") & (figure3.spread == 0.01)
    ]["sd"].iloc[0]
    assert built_macros["FigureThreeEdgeSdAtOnePct"] == f"{edge_sd_1pct:.3f}"


# ---------------------------------------------------------------------------
# Specific prose claims (each one Jimmy's review flagged)
# ---------------------------------------------------------------------------
def _table2() -> pd.DataFrame:
    path = OUTPUT_DIR / "table2.csv"
    if not path.exists():
        pytest.skip("table2.csv not built; run `doit table2`")
    return pd.read_csv(path)


def _figure3() -> pd.DataFrame:
    path = OUTPUT_DIR / "figure3.csv"
    if not path.exists():
        pytest.skip("figure3.csv not built; run `doit figure3`")
    return pd.read_csv(path)


def _figure2() -> pd.DataFrame:
    path = OUTPUT_DIR / "figure2.csv"
    if not path.exists():
        pytest.skip("figure2.csv not built; run `doit figure2`")
    return pd.read_csv(path)


def test_report_claim_edge_within_one_sd_of_truth_in_panel_a():
    """'within one standard deviation of the truth at every row' (Panel A)."""
    panel_a_edge = _table2()[
        (_table2().panel == "A") & (_table2().estimator == "EDGE")
    ]
    for _, row in panel_a_edge.iterrows():
        true_pct = 100 * row["spread"]
        gap_in_sd = abs(row["mean"] - true_pct) / row["sd"]
        assert gap_in_sd <= 1.0, (
            f"EDGE at Panel A S={true_pct}% is {gap_in_sd:.2f} sd off the truth"
        )


def test_report_claim_roll_more_than_twice_truth_at_small_spread():
    """'Roll overshoots to \\TableTwoRollMeanALow\\% ... more than twice the truth'."""
    roll_mean_pct = _table2()[
        (_table2().panel == "A")
        & (_table2().estimator == "Roll")
        & (_table2().spread == 0.005)
    ]["mean"].iloc[0]
    assert roll_mean_pct > 2 * 0.5, roll_mean_pct


def test_report_claim_cs_collapses_in_panel_b_at_small_spread():
    """'In Panel B at the same spread CS collapses to \\TableTwoCsMeanBLow\\%'."""
    cs_mean_pct = _table2()[
        (_table2().panel == "B")
        & (_table2().estimator == "CS")
        & (_table2().spread == 0.005)
    ]["mean"].iloc[0]
    # "collapses" means orders-of-magnitude below the 0.5% truth.
    assert cs_mean_pct < 0.1, cs_mean_pct


def test_report_claim_edge_below_every_dge_at_every_spread():
    """'EDGE's line lies below every individual DGE line at all 16 spreads'."""
    wide = _figure3().pivot(index="spread", columns="estimator", values="sd")
    for dge in ("OHL", "OHLC", "CHL", "CHLO"):
        worse_than_dge = wide["EDGE"] < wide[dge]
        bad = wide.index[~worse_than_dge].tolist()
        assert not bad, f"EDGE sd >= {dge} sd at spreads {bad}"


def test_report_claim_gmm_crosses_below_edge_in_the_middle_range():
    """'GMM dips below EDGE in the middle range (from X% to Y%), by up to Z%'.

    Three conditions the prose claim implies (Jimmy's #30 follow-up review):
    (1) every spread *inside* the range has GMM < EDGE (otherwise the
        "range" would have holes), (2) every spread *outside* the range has
        GMM >= EDGE (the symmetric "sits above" half), and (3) the range
        has spreads on both sides so it is a genuinely middle range.
    """
    low, high, shortfall = mm._gmm_crossing(_figure3())
    wide = _figure3().pivot(index="spread", columns="estimator", values="sd")
    inside = wide.index[(wide.index >= low) & (wide.index <= high)]
    outside = wide.index[(wide.index < low) | (wide.index > high)]
    below_everywhere_inside = (wide.loc[inside, "GMM"] < wide.loc[inside, "EDGE"]).all()
    above_everywhere_outside = (
        wide.loc[outside, "GMM"] >= wide.loc[outside, "EDGE"]
    ).all()
    has_spreads_on_both_sides = (wide.index < low).any() and (wide.index > high).any()
    assert below_everywhere_inside, (
        "GMM is not below EDGE at every spread inside the crossing range"
    )
    assert above_everywhere_outside, (
        "GMM is not above EDGE at every spread outside the crossing range"
    )
    assert has_spreads_on_both_sides, (
        "the GMM-below-EDGE range reaches an endpoint of the Figure 3 grid; "
        "it is not a middle range"
    )
    assert shortfall > 0  # the "by up to Z%" quantity is positive


def test_report_claim_ohl_and_gmm_ratios_at_one_percent_match_the_data():
    """The 'S=1%' demo line quotes OHL/EDGE and GMM/EDGE ratios."""
    wide = _figure3().pivot(index="spread", columns="estimator", values="sd")
    at_1pct = wide.loc[0.01]
    assert at_1pct["OHL"] / at_1pct["EDGE"] > 1  # OHL worse than EDGE at S=1%
    assert at_1pct["GMM"] / at_1pct["EDGE"] > 1  # GMM worse than EDGE at S=1%


def test_report_claim_gmm_does_not_beat_every_dge_at_small_spreads():
    """'Equal weighting alone does not beat every DGE: at the smallest spreads
    OHLC and CHLO are more precise than GMM.' (Jimmy's #30 follow-up review.)

    At S=0.5% GMM's sd must exceed both OHLC's and CHLO's: equal weighting
    is beaten by two of the four DGEs that it averages. This failure of the
    first half of the "averaging the four DGEs helps, but variance-weighting
    helps more" claim motivated rewriting the paragraph.
    """
    wide = _figure3().pivot(index="spread", columns="estimator", values="sd")
    at_half = wide.loc[0.005]
    assert at_half["GMM"] > at_half["OHLC"], (
        f"At S=0.5% GMM sd ({at_half['GMM']:.3f}) does not exceed OHLC's "
        f"({at_half['OHLC']:.3f}); the prose's 'GMM does not beat every DGE' "
        f"claim no longer holds"
    )
    assert at_half["GMM"] > at_half["CHLO"], (
        f"At S=0.5% GMM sd ({at_half['GMM']:.3f}) does not exceed CHLO's "
        f"({at_half['CHLO']:.3f}); the prose's 'GMM does not beat every DGE' "
        f"claim no longer holds"
    )


# ---------------------------------------------------------------------------
# Figure 2 claim tests (paper's single-series design; p. 6 claims)
# ---------------------------------------------------------------------------
def test_report_claim_figure2_edge_unbiased_at_every_frequency():
    """'EDGE's estimate is within \\FigureTwoEdgeMaxAbsErrPct{} percentage
    points of the true 1% at every frequency.' Paper (p. 6): EDGE
    ``produces unbiased estimates regardless of the number of trades''.

    At the paper's 210,000-bar design, EDGE's absolute error stays within
    0.1pp of 1% across all 12 frequencies (Jimmy's measurement over 3
    seeds). A wider tolerance here would admit the 2,100-bar noise-driven
    reading the previous prose contained.
    """
    from simulations.figure2 import (  # noqa: PLC0415
        FIGURE2_SPREAD,
        FIGURE2_TRADES_PER_DAY,
    )
    edge_estimates = _figure2()[_figure2().estimator == "EDGE"].set_index(
        "trades_per_day"
    )["estimate"]
    assert set(edge_estimates.index) == set(FIGURE2_TRADES_PER_DAY)
    max_err_pct = (edge_estimates - FIGURE2_SPREAD).abs().max() * 100
    assert max_err_pct < 0.1, (
        f"EDGE max |estimate - 1%| across {len(FIGURE2_TRADES_PER_DAY)} "
        f"frequencies = {max_err_pct:.3f}pp, above the 0.1pp tolerance "
        f"the prose's 'unbiased at every frequency' claim relies on"
    )


def test_report_claim_figure2_cs_floored_at_low_frequency():
    """'CS is floored to \\FigureTwoCsEstimateAtOneTradePct\\% through
    \\FigureTwoCsZeroThroughTradesPerDay{} trades per day (Eq. 26).'
    Paper (p. 6): CS ``returns an estimate of zero in the simulations
    that use less than ten trades per day''.

    At the paper's design, CS is exactly zero at every trades-per-day
    point at or below 10 (Jimmy's three-seed check extends the floor
    through 15). Pinned here as ``<= 10'' to keep the claim verifiable
    across small rerun variations above that cutoff.
    """
    cs = _figure2()[_figure2().estimator == "CS"].set_index("trades_per_day")
    for tpd in (1, 2, 3, 5, 7, 10):
        assert cs.loc[tpd, "estimate"] == 0.0, (
            f"CS at {tpd} trade/day is {cs.loc[tpd, 'estimate']:.4f}, "
            f"not the Eq. 26 zero the paper reports on p. 6"
        )


def test_report_claim_figure2_cs_rises_to_truth_at_dense_trading():
    """'CS... reaches \\FigureTwoCsEstimateAtMaxTradesPct\\% at the dense
    end.' Paper (p. 6) has CS at 1.0% at 390 trades/day.

    A loose 0.05pp window around 1% is enough: CS is the dense-trading
    best case for the Corwin-Schultz estimator and the single-series
    draw at 210,000 bars is tight.
    """
    from simulations.figure2 import FIGURE2_SPREAD  # noqa: PLC0415
    cs_at_max = _figure2()[
        (_figure2().estimator == "CS") & (_figure2().trades_per_day == 390)
    ]["estimate"].iloc[0]
    assert abs(cs_at_max - FIGURE2_SPREAD) < 0.0005, (
        f"CS at 390 trades/day is {cs_at_max:.4f}, not within 0.05pp of "
        f"the true spread {FIGURE2_SPREAD}"
    )


def test_report_claim_figure2_ar_significantly_biased_at_low_frequency():
    """'AR is \\FigureTwoArEstimateAtOneTradePct\\% at
    \\FigureTwoTradesMin{} trade per day.' Paper (p. 6): AR ``is still
    significantly biased in the simulations that use only a few trades
    per day''. The paper gives no exact figure; the 0.31% in our prose
    is a macro drawn from the current CSV.

    Pins the ``significantly biased'' claim without re-reading the
    macro: AR at 1 trade per day must be below half the true spread.
    Holds at the paper's 210,000-bar design for all three seeds Jimmy
    checked (2024, 11, 12), and for every 2,100-bar draw in Jimmy's
    40-seed sweep where AR ranged 0.00% to 0.52% at this frequency.
    """
    from simulations.figure2 import FIGURE2_SPREAD  # noqa: PLC0415
    ar_at_one = _figure2()[
        (_figure2().estimator == "AR") & (_figure2().trades_per_day == 1)
    ]["estimate"].iloc[0]
    assert ar_at_one < 0.5 * FIGURE2_SPREAD, (
        f"AR at 1 trade/day is {ar_at_one:.4f}, not clearly below half "
        f"the true spread {FIGURE2_SPREAD}; the paper's 'significantly "
        f"biased' claim no longer visibly holds"
    )


def test_report_claim_figure2_ar_near_truth_from_fifty_trades_per_day():
    """'AR... converges to the truth as trading thickens.' Paper (p. 6)
    says only that all three estimators are unbiased at 390 trades per
    day, with no quantitative threshold for AR specifically. The 0.05pp
    / 50-trades-per-day values below are *our* thresholds, kept as
    ``AR_NEAR_TRUTH_THRESHOLD_PCT`` / ``AR_NEAR_TRUTH_FROM_TRADES_PER_DAY``
    in ``simulations.figure2`` so this test and ``make_macros.py`` read
    from one source. Both held in Jimmy's three-seed 210,000-bar check
    on PR #32 (seeds 2024, 11, 12).
    """
    from simulations.figure2 import (  # noqa: PLC0415
        AR_NEAR_TRUTH_FROM_TRADES_PER_DAY,
        AR_NEAR_TRUTH_THRESHOLD_PCT,
        FIGURE2_SPREAD,
        FIGURE2_TRADES_PER_DAY,
    )
    ar = _figure2()[_figure2().estimator == "AR"].set_index("trades_per_day")
    dense_tpds = tuple(
        t for t in FIGURE2_TRADES_PER_DAY if t >= AR_NEAR_TRUTH_FROM_TRADES_PER_DAY
    )
    for tpd in dense_tpds:
        err_pct = abs(ar.loc[tpd, "estimate"] - FIGURE2_SPREAD) * 100
        assert err_pct < AR_NEAR_TRUTH_THRESHOLD_PCT, (
            f"AR at {tpd} trade/day is {ar.loc[tpd, 'estimate']:.4f}, "
            f"{err_pct:.3f}pp off the true spread (our threshold "
            f"AR_NEAR_TRUTH_THRESHOLD_PCT = {AR_NEAR_TRUTH_THRESHOLD_PCT}pp)"
        )
