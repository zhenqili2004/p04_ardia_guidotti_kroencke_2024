"""
Figures, LaTeX tables and number macros for the extension's report section
(reports/extension.tex) and its ChartBook pages.

Everything here is read from the experiment outputs in `_output/extension/`
(written by experiments.py and verdicts.py). Nothing is simulated or
re-estimated: this module only selects cells, formats numbers and draws.

Outputs, all in `_output/extension/`:

    fig_<name>.pdf          figures for the LaTeX report
    fig_<name>.html         the same figures as standalone pages for the
                            ChartBook site (the SVG is embedded inline)
    tab_<name>.tex          tables (tabular only, booktabs rules) for
                            \\input in the report; captions live in the report
    extension_macros.tex    every number the report's prose cites, as a
                            \\newcommand, so that no statistic is typed by hand

Figures
-------
splitting_bias        mean spread estimates against rho at 390 trades per
                      bar: the four DGEs against S and S*sqrt(1 - rho_b),
                      and EDGE against the prediction S*sqrt(1 - w2*rho_b)
                      next to AR, CS, Roll and sqrt(mean x1)
rho_hat_vs_truth      the distribution of rho_hat against the realized
                      boundary correlation rho_b, at 390 and at 5 trades
reliability_trades    the two pre-registered accuracy criteria (EDGE's
                      predicted bias, rho_hat's median bias) over trades
                      per bar x rho, with the pre-registered region marked
reliability_precision the sd of rho_hat, and the share of trials that
                      `edge_diagnostics` flags as reliable, over sample size
                      x spread / volatility
prob_thinning         rho_hat when trading thins through minutes without
                      trades, under the two sign-persistence models,
                      against rho_b's formula

Tables
------
splitting             spread estimates at 390 trades for selected rho
rho_hat               rho_hat's accuracy and inference at 390 trades
verdicts              the pre-registered criteria: where they were scored,
                      how many cells passed, and which cells did not
paper_design          the paper's own design (e1p) at rho = 0 next to the
                      paper's Table 2, Panel A: a consistency check, not a
                      replication

Run
---
    python src/extension/make_exhibits.py

`doit extension_exhibits` runs it after the experiments and the verdicts.
"""

# Shim so direct-script invocation (`python src/extension/make_exhibits.py`)
# finds sibling top-level packages (extension, settings).
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

import html
import io
import re

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LogNorm
from matplotlib.patches import Rectangle

from extension import criteria
from extension.diagnostics import RELIABLE_MAX_RHO_SE, RELIABLE_MIN_BARS
from extension.experiments import EXPERIMENTS, N_TRIALS, output_paths
from extension.predictions import boundary_rho_time
from extension.verdicts import VERDICTS_FILE
from settings import config

# The paper's Table 2, from the replication's transcription (one copy in the
# repository). Its keys are spreads as proportions; TRIALS_FULL is the
# paper's number of simulated months.
from simulations.paper_values import TABLE2_ESTIMATORS, TABLE2_PANEL_A
from simulations.paper_values import TRIALS_FULL as TABLE2_N_SIMULATIONS

# ---------------------------------------------------------------------------
# Output names (dodo.py lists the same files as targets).
# ---------------------------------------------------------------------------
FIGURES = (
    "splitting_bias",
    "rho_hat_vs_truth",
    "reliability_trades",
    "reliability_precision",
    "prob_thinning",
)
TABLES = ("splitting", "rho_hat", "verdicts", "paper_design")
MACROS_FILE = "extension_macros.tex"


def exhibit_paths(output_dir: Path) -> list[Path]:
    """Every file this module writes, in a fixed order."""
    paths = []
    for name in FIGURES:
        paths += [output_dir / f"fig_{name}.pdf", output_dir / f"fig_{name}.html"]
    paths += [output_dir / f"tab_{name}.tex" for name in TABLES]
    paths.append(output_dir / MACROS_FILE)
    return paths


# ---------------------------------------------------------------------------
# Which cells the exhibits show.
# ---------------------------------------------------------------------------
MAIN_TRADES = 390  # every minute of the trading day trades (e1's dense end)
THIN_TRADES = 5  # a thinly traded design for the second rho_hat panel
TABLE_RHOS = (0.0, 0.2, 0.4, 0.6, 0.8)
# Rows of the rho_hat table whose z-test rejection rates its caption cites.
TABLE_REJECT_LOW_RHO = 0.2
TABLE_REJECT_HIGH_RHO = 0.4
SMALL_RHO = 0.3  # where the overidentification test's power is quoted
THIN_RHO = 0.5  # where rho_hat's thin-trading bias is quoted
THIN_RHO_TRADES = (2, 5, 10, 20, 50)
E1B_RHO = 0.5
E6_N_BARS = 2000
PAPER_RHO_MAX = 0.8  # largest rho in the e1 and e1p grids

# Words, because LaTeX command names cannot contain digits.
_NUMBER_WORDS = {2: "Two", 5: "Five", 10: "Ten", 20: "Twenty", 50: "Fifty"}
_PROB_WORDS = {0.5: "Half", 0.25: "Quarter", 0.1: "Tenth", 0.05: "Twentieth"}

ESTIMATOR_LABELS = {
    "EDGE": "EDGE",
    "AR": "AR",
    "CS": "CS",
    "Roll": "Roll",
    "spread_x1": r"$\sqrt{\bar x_1}$",
    "OHL": "OHL",
    "CHL": "CHL",
    "OHLC": "OHLC",
    "CHLO": "CHLO",
}
ESTIMATOR_STYLES = {
    "EDGE": {"color": "black", "marker": "o"},
    "AR": {"color": "tab:blue", "marker": "s"},
    "CS": {"color": "tab:orange", "marker": "^"},
    "Roll": {"color": "tab:green", "marker": "v"},
    "spread_x1": {"color": "tab:red", "marker": "D"},
    "OHL": {"color": "tab:blue", "marker": "s"},
    "CHL": {"color": "tab:cyan", "marker": "s", "markerfacecolor": "none", "markersize": 9},
    "OHLC": {"color": "tab:purple", "marker": "^"},
    "CHLO": {"color": "tab:pink", "marker": "^", "markerfacecolor": "none", "markersize": 9},
}

# Deterministic SVG ids, so a rebuild of the same data gives the same page.
plt.rcParams["svg.hashsalt"] = "edge-extension"


# ---------------------------------------------------------------------------
# Inputs.
# ---------------------------------------------------------------------------
def load_inputs(output_dir: Path) -> dict[str, pd.DataFrame]:
    """The experiment summaries, e1's trials and the verdicts."""
    inputs = {
        name: pd.read_parquet(output_paths(name, output_dir)[0])
        for name in EXPERIMENTS
    }
    inputs["e1_trials"] = pd.read_parquet(
        output_paths("e1", output_dir)[1],
        columns=["trades", "rho", "rho_hat", "rho_b_realized"],
    )
    inputs["verdicts"] = pd.read_parquet(output_dir / VERDICTS_FILE)
    return inputs


def select(df: pd.DataFrame, **conditions) -> pd.DataFrame:
    """Rows matching every condition (floats compared with np.isclose)."""
    mask = np.ones(len(df), dtype=bool)
    for column, value in conditions.items():
        values = df[column].to_numpy()
        if isinstance(value, float):
            mask &= np.isclose(values.astype(float), value)
        else:
            mask &= values == value
    return df[mask]


def one(df: pd.DataFrame, **conditions) -> pd.Series:
    """The single row matching the conditions; anything else is an error."""
    rows = select(df, **conditions)
    if len(rows) != 1:
        raise ValueError(f"expected one row for {conditions}, found {len(rows)}")
    return rows.iloc[0]


def predicted_spread(edge_row: pd.Series) -> float:
    """S * sqrt(1 - w2 * rho_b): the root of the cell's mean predicted S^2."""
    return float(np.sqrt(edge_row["mean_predicted_s2"]))


def prediction_error(edge_row: pd.Series) -> float:
    """mean S_hat^2 / mean predicted S^2 - 1 (the criterion's statistic, signed)."""
    return float(edge_row["mean_s2"] / edge_row["mean_predicted_s2"] - 1.0)


def describe_cells(rows: pd.DataFrame, base_ratio: float, base_bars: float) -> str:
    """Design cells of some verdict rows, in words, for the report's prose.

    Cells are grouped by spread / volatility, trades per bar and the chance
    that a minute trades; each group lists its rho values, and gives its
    spread / volatility and sample sizes only where they differ from the base
    design (`base_ratio`, `base_bars`). For example,
    "$\\rho=0.6$ with 100 trades per bar and $\\rho\\in\\{0.7, 0.8\\}$ with 390
    trades per bar". No rows give "no cell".
    """
    if rows.empty:
        return "no cell"
    phrases = []
    keys = ["spread_to_volatility", "trades", "prob"]
    for (ratio, trades, prob), g in rows.groupby(keys, sort=True):
        rhos = sorted(g.rho.unique())
        if len(rhos) == 1:
            text = f"$\\rho={short(rhos[0])}$"
        else:
            text = "$\\rho\\in\\{" + ", ".join(short(r) for r in rhos) + "\\}$"
        text += f" with {integer(trades)} trades per bar"
        if not np.isclose(prob, 1.0):
            text += f", a minute trading with probability {short(prob)},"
        if not np.isclose(ratio, base_ratio):
            text += f" at $S/\\sigma={short(ratio)}$"
        bars = sorted(g.n_bars.unique())
        if len(bars) > 1 or not np.isclose(bars[0], base_bars):
            text += " (" + " and ".join(integer(b) for b in bars) + " bars)"
        phrases.append(text.rstrip(","))
    if len(phrases) == 1:
        return phrases[0]
    return ", ".join(phrases[:-1]) + " and " + phrases[-1]


# ---------------------------------------------------------------------------
# Number formatting for LaTeX.
# ---------------------------------------------------------------------------
def fmt(x: float, decimals: int) -> str:
    """Fixed-point number; a negative sign becomes LaTeX's minus."""
    text = f"{x:.{decimals}f}"
    if text.startswith("-") and float(text) == 0.0:
        text = text[1:]  # no "-0.00"
    return text.replace("-", "$-$")


def pct(x: float, decimals: int) -> str:
    """A share as a percentage number (the % sign is written in the report)."""
    return fmt(100.0 * x, decimals)


def signed_pct(x: float, decimals: int) -> str:
    """A signed percentage, with an explicit plus sign."""
    text = f"{100.0 * x:+.{decimals}f}"
    return text.replace("-", "$-$").replace("+", "$+$")


def integer(n: float) -> str:
    """An integer with LaTeX thousands separators: 2000 -> 2{,}000."""
    return f"{int(round(n)):,}".replace(",", "{,}")


def short(x: float) -> str:
    """A design parameter as written in a grid: 0.5, 0.33, 2, 0.05."""
    return f"{x:g}"


def latex_scientific(x: float) -> str:
    """0 -> 0; 1.2e-16 -> $1.2\\times 10^{-16}$."""
    if x == 0.0:
        return "0"
    mantissa, exponent = f"{x:.1e}".split("e")
    return f"${mantissa}\\times 10^{{{int(exponent)}}}$"


# ---------------------------------------------------------------------------
# Macros.
# ---------------------------------------------------------------------------
MACRO_NAME = re.compile(r"^Ext[A-Za-z]+$")


def build_macros(inputs: dict[str, pd.DataFrame]) -> dict[str, str]:
    """Every number cited in reports/extension.tex, keyed by macro name."""
    e1, e1b, e6, e1p = (inputs[k] for k in ("e1", "e1b", "e6", "e1p"))
    verdicts = inputs["verdicts"]
    m: dict[str, str] = {}

    main = select(e1, trades=MAIN_TRADES)
    edge_main = main[main.estimator == "EDGE"].set_index("rho")
    rho_main = main[main.estimator == "rho_hat"].set_index("rho")
    rho_max = float(e1.rho.max())

    # Design.
    m["ExtNTrials"] = integer(N_TRIALS["default"])
    m["ExtNBars"] = integer(e1.n_bars.iloc[0])
    m["ExtTradesMain"] = integer(MAIN_TRADES)
    m["ExtTradesThin"] = integer(THIN_TRADES)
    m["ExtTradesMin"] = integer(e1.trades.min())
    m["ExtSpreadPct"] = short(100.0 * e1.spread.iloc[0])
    m["ExtSigmaRatio"] = short(e1.spread_to_volatility.iloc[0])
    m["ExtRhoMax"] = short(rho_max)

    # Order splitting at 390 trades per bar (Figure: splitting_bias).
    # The text cites EDGE at all three rho, its prediction where rho > 0, and
    # the weight w2 and the RMSE at the two ends of the grid.
    for name, rho in (("Zero", 0.0), ("Half", THIN_RHO), ("Max", rho_max)):
        row = one(edge_main.reset_index(), rho=rho)
        m[f"ExtEdgeRho{name}"] = pct(row["mean"], 2)
        if name != "Zero":
            m[f"ExtPredRho{name}"] = pct(predicted_spread(row), 2)
        if name != "Half":
            m[f"ExtWtwoRho{name}"] = fmt(row["mean_w2"], 2)
            m[f"ExtEdgeRmseRho{name}"] = fmt(1e4 * row["rmse_open_close"], 1)
    for estimator, key in (("AR", "Ar"), ("CS", "Cs"), ("Roll", "Roll"), ("spread_x1", "Xone")):
        row = one(main, estimator=estimator, rho=rho_max)
        m[f"Ext{key}RhoMax"] = pct(row["mean"], 2)
    m["ExtHalfRho"] = short(THIN_RHO)

    # rho_hat at 390 trades (Figure: rho_hat_vs_truth, Table: rho_hat).
    m["ExtRhoHatMaxAbsBiasMain"] = fmt(rho_main["median_bias"].abs().max(), 3)
    m["ExtRhoHatSdRhoZero"] = fmt(one(rho_main.reset_index(), rho=0.0)["sd"], 3)
    m["ExtRhoHatSdRhoMax"] = fmt(one(rho_main.reset_index(), rho=rho_max)["sd"], 3)
    region = criteria.APPLICABLE_REGION
    rho_scored = e1[(e1.estimator == "rho_hat") & (e1.trades >= region["min_trades_per_bar"])]
    se_ratio = rho_scored["mean_se"] / rho_scored["sd"] - 1.0
    m["ExtSeRatioLow"] = signed_pct(se_ratio.min(), 0)
    m["ExtSeRatioHigh"] = signed_pct(se_ratio.max(), 0)
    m["ExtSmallRho"] = short(SMALL_RHO)
    m["ExtRejectRhoZero"] = pct(one(rho_main.reset_index(), rho=0.0)["reject_rate"], 1)
    m["ExtRejectSmallRho"] = pct(one(rho_main.reset_index(), rho=SMALL_RHO)["reject_rate"], 1)
    # The rho_hat table's caption cites its own rows (TABLE_RHOS): the rate at
    # a small rho, and the lowest rate from a larger rho on.
    reject = {rho: float(one(rho_main.reset_index(), rho=rho)["reject_rate"]) for rho in TABLE_RHOS}
    m["ExtTabRhoLow"] = short(TABLE_REJECT_LOW_RHO)
    m["ExtRejectTabRhoLow"] = pct(reject[TABLE_REJECT_LOW_RHO], 1)
    m["ExtTabRhoHigh"] = short(TABLE_REJECT_HIGH_RHO)
    m["ExtRejectTabRhoHighMin"] = pct(
        min(rate for rho, rate in reject.items() if rho >= TABLE_REJECT_HIGH_RHO), 1
    )

    # Thin trading (Figure: reliability_trades).
    rho_half = select(e1, estimator="rho_hat", rho=THIN_RHO)
    for trades in THIN_RHO_TRADES:
        row = one(rho_half, trades=trades)
        m[f"ExtThinMedian{_NUMBER_WORDS[trades]}"] = fmt(row["median"], 2)
        m[f"ExtThinTrades{_NUMBER_WORDS[trades]}"] = integer(trades)

    # Thinning by minutes without trades (Figure: prob_thinning).
    time = select(e1b, rho=E1B_RHO, persistence="time")
    trade = select(e1b, rho=E1B_RHO, persistence="trade")
    for prob, word in _PROB_WORDS.items():
        row = one(time, estimator="rho_hat", prob=prob)
        m[f"ExtProb{word}"] = short(prob)
        m[f"ExtRhoBProb{word}"] = fmt(row["rho_b_realized_mean"], 3)
        m[f"ExtRhoHatProb{word}"] = fmt(row["median"], 3)
    trade_edge = trade[trade.estimator == "EDGE"]["mean"]
    trade_rho_b = trade[trade.estimator == "rho_hat"]["rho_b_realized_mean"]
    m["ExtThinningRho"] = short(E1B_RHO)
    m["ExtRhoBTradeMin"] = fmt(trade_rho_b.min(), 2)
    m["ExtEdgeTradeMin"] = pct(trade_edge.min(), 2)

    # Precision (Figure: reliability_precision).
    rho6 = e6[e6.estimator == "rho_hat"]
    ratios = sorted(rho6.spread_to_volatility.unique())
    for word, ratio in zip(("Tiny", "Low", "Main", "High"), ratios):
        m[f"ExtRatio{word}"] = short(ratio)
        if word != "Tiny":  # at the smallest ratio the text cites ExtSdTinyMin
            m[f"ExtSdRatio{word}"] = fmt(
                one(rho6, n_bars=E6_N_BARS, spread_to_volatility=ratio)["sd"], 3
            )
    tiny = select(rho6, spread_to_volatility=float(ratios[0]))
    m["ExtSdTinyMin"] = fmt(tiny["sd"].min(), 2)
    m["ExtReliableShareTiny"] = pct(
        one(tiny, n_bars=E6_N_BARS)["reliable_rate"], 1
    )
    m["ExtSixBars"] = integer(E6_N_BARS)
    m["ExtSixRho"] = short(float(rho6.rho.iloc[0]))
    m["ExtReliableMinBars"] = integer(RELIABLE_MIN_BARS)
    m["ExtReliableMaxSe"] = fmt(RELIABLE_MAX_RHO_SE, 2)

    # Pre-registered criteria (Table: verdicts).
    m["ExtRegionMinTrades"] = integer(region["min_trades_per_bar"])
    m["ExtRegionMinBars"] = integer(region["min_n_bars"])
    m["ExtRegionMinRatio"] = short(region["min_spread_to_volatility"])
    check = criteria.PREDICTION_CHECK_REGION
    m["ExtPredMinTrades"] = integer(check["min_trades_per_bar"])
    m["ExtPredMinBars"] = integer(check["min_n_bars"])
    m["ExtPredTolPct"] = pct(criteria.PREDICTION_MAX_REL_ERROR_S2, 0)
    m["ExtBiasTol"] = fmt(criteria.RHO_HAT_MAX_ABS_MEDIAN_BIAS, 2)
    m["ExtCovLowPct"] = pct(criteria.RHO_HAT_COVERAGE_RANGE[0], 0)
    m["ExtCovHighPct"] = pct(criteria.RHO_HAT_COVERAGE_RANGE[1], 0)
    m["ExtCiLevelPct"] = pct(criteria.RHO_HAT_CI_LEVEL, 0)
    m["ExtBidaskTol"] = latex_scientific(criteria.EDGE_VS_BIDASK_ABS_TOL)
    tally = verdicts.groupby("criterion")["passed"].agg(["sum", "size"])
    for criterion, key in (
        ("prediction_order_splitting", "Pred"),
        ("rho_hat_median_bias", "Bias"),
        ("rho_hat_coverage", "Cov"),
    ):
        m[f"Ext{key}Pass"] = integer(tally.loc[criterion, "sum"])
        m[f"Ext{key}Total"] = integer(tally.loc[criterion, "size"])
    bidask = one(verdicts, criterion="edge_vs_bidask")
    m["ExtBidaskDiff"] = latex_scientific(float(bidask["value"]))
    # Over-coverage of the realized rho_b at 390 trades, next to the coverage
    # of the design's rho_b_expected (a supplementary column).
    coverage = verdicts[verdicts.criterion == "rho_hat_coverage"]["value"]
    m["ExtCovOverMax"] = pct(coverage.max(), 1)
    # Every cell that missed, in words, so the prose names all the misses and
    # stays true after a rerun.
    base = {
        "base_ratio": float(e1.spread_to_volatility.iloc[0]),
        "base_bars": float(e1.n_bars.iloc[0]),
    }
    failed = verdicts[~verdicts["passed"].astype(bool)]
    cov = failed[failed.criterion == "rho_hat_coverage"]
    m["ExtPredMissCells"] = describe_cells(
        failed[failed.criterion == "prediction_order_splitting"], **base
    )
    m["ExtBiasMissCells"] = describe_cells(
        failed[failed.criterion == "rho_hat_median_bias"], **base
    )
    m["ExtCovUnderCells"] = describe_cells(cov[cov.value < cov.threshold_low], **base)
    m["ExtCovOverCells"] = describe_cells(cov[cov.value > cov.threshold_high], **base)
    m["ExtCovExpectedMin"] = pct(rho_main["coverage_expected"].min(), 1)
    m["ExtCovExpectedMax"] = pct(rho_main["coverage_expected"].max(), 1)

    # The paper's design (Table: paper_design).
    m["ExtPaperBars"] = integer(e1p.n_bars.iloc[0])
    m["ExtPaperVolPct"] = short(100.0 * e1p.volatility.iloc[0])
    m["ExtPaperSims"] = integer(TABLE2_N_SIMULATIONS)
    for spread, word in ((0.01, "One"), (0.03, "Three")):
        rows = select(e1p, spread=spread, trades=MAIN_TRADES, rho=0.0)
        paper = TABLE2_PANEL_A[spread]
        m[f"ExtPaperSpread{word}"] = short(100 * spread)
        for estimator, key in (("EDGE", "Edge"), ("CS", "Cs")):
            ours = one(rows, estimator=estimator)
            m[f"ExtPaper{key}{word}"] = fmt(paper[estimator][0], 2)
            m[f"ExtOur{key}{word}"] = pct(ours["mean"], 2)
            gap = (100 * ours["mean"] - paper[estimator][0]) / (
                100 * ours["sd"] / np.sqrt(ours["n_valid"])
            )
            m[f"ExtGap{key}{word}"] = fmt(gap, 1)
    p1 = select(e1p, spread=0.01, trades=MAIN_TRADES)
    m["ExtFnpeEdgeRhoZero"] = pct(one(p1, estimator="EDGE", rho=0.0)["fnpe"], 0)
    m["ExtFnpeEdgeRhoMax"] = pct(one(p1, estimator="EDGE", rho=PAPER_RHO_MAX)["fnpe"], 0)
    m["ExtPaperRhoSd"] = fmt(one(p1, estimator="rho_hat", rho=0.0)["sd"], 2)

    bad = [name for name in m if not MACRO_NAME.match(name)]
    if bad:
        raise ValueError(f"invalid LaTeX macro names: {bad}")
    return m


def write_macros(macros: dict[str, str], path: Path) -> None:
    lines = [
        "% Generated by src/extension/make_exhibits.py from _output/extension/.",
        "% Do not edit: rerun `doit extension_exhibits` instead.",
    ]
    lines += [f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in macros.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Tables (tabular environments only; captions are in reports/extension.tex).
# ---------------------------------------------------------------------------
def _tabular(df: pd.DataFrame, column_format: str) -> str:
    return df.to_latex(index=False, escape=False, column_format=column_format)


def table_splitting(e1: pd.DataFrame) -> pd.DataFrame:
    """Spread estimates (%) at 390 trades for TABLE_RHOS."""
    main = select(e1, trades=MAIN_TRADES)
    rows = []
    for rho in TABLE_RHOS:
        edge = one(main, estimator="EDGE", rho=rho)
        rows.append(
            {
                r"$\rho$": short(rho),
                r"$\rho_b$": fmt(edge["rho_b_realized_mean"], 2),
                r"$\bar w_2$": fmt(edge["mean_w2"], 2),
                "EDGE": pct(edge["mean"], 2),
                "Predicted": pct(predicted_spread(edge), 2),
                "AR": pct(one(main, estimator="AR", rho=rho)["mean"], 2),
                "CS": pct(one(main, estimator="CS", rho=rho)["mean"], 2),
                "Roll": pct(one(main, estimator="Roll", rho=rho)["mean"], 2),
                r"$\sqrt{\bar x_1}$": pct(one(main, estimator="spread_x1", rho=rho)["mean"], 2),
                "EDGE RMSE (bp)": fmt(1e4 * edge["rmse_open_close"], 1),
            }
        )
    return pd.DataFrame(rows)


def table_rho_hat(e1: pd.DataFrame) -> pd.DataFrame:
    """rho_hat's accuracy and inference at 390 trades for TABLE_RHOS."""
    main = select(e1, trades=MAIN_TRADES, estimator="rho_hat")
    rows = []
    for rho in TABLE_RHOS:
        r = one(main, rho=rho)
        rows.append(
            {
                r"$\rho$": short(rho),
                r"$\rho_b$": fmt(r["rho_b_realized_mean"], 3),
                r"median $\hat\rho$": fmt(r["median"], 3),
                r"sd($\hat\rho$)": fmt(r["sd"], 3),
                "mean SE": fmt(r["mean_se"], 3),
                r"coverage (\%)": pct(r["coverage"], 1),
                r"$z$ rejects (\%)": pct(r["reject_rate"], 1),
            }
        )
    return pd.DataFrame(rows)


# (criterion in words, where it is scored when it is not the region's cells)
_CRITERION_TEXT = {
    "edge_vs_bidask": (
        r"\texttt{edge} equals \texttt{bidask.edge}",
        "reference data",
    ),
    "prediction_order_splitting": (
        r"EDGE's mean $\hat S^2$ within the tolerance of $S^2(1-\bar w_2\rho_b)$",
        None,
    ),
    "rho_hat_median_bias": (
        r"$|\mathrm{median}(\hat\rho-\rho_b)|$ within the tolerance",
        None,
    ),
    "rho_hat_coverage": (
        r"coverage of $\rho_b$ inside the band",
        None,
    ),
}


def _cell_label(row: pd.Series) -> str:
    """How a verdict row's cell is written in the table."""
    if row["experiment"] == "e1":
        return f"{integer(row['trades'])} trades, $\\rho={short(row['rho'])}$"
    if row["experiment"] == "e1b":
        return f"prob ${short(row['prob'])}$, {row['persistence']}, $\\rho={short(row['rho'])}$"
    if row["experiment"] == "e6":
        return (
            f"$N={integer(row['n_bars'])}$, "
            f"$S/\\sigma={short(row['spread_to_volatility'])}$"
        )
    return str(row["experiment"])


def table_verdicts(verdicts: pd.DataFrame) -> pd.DataFrame:
    """One row per criterion: where scored, cells passed / scored, misses."""
    rows = []
    for criterion, group in verdicts.groupby("criterion", sort=False):
        text, where = _CRITERION_TEXT[criterion]
        misses = group[~group["passed"]]
        decimals = 3
        missed = "; ".join(
            f"{r['experiment']}: {_cell_label(r)} ({fmt(r['value'], decimals)})"
            for _, r in misses.iterrows()
        )
        experiments = ", ".join(sorted(group["experiment"].unique()))
        rows.append(
            {
                "Criterion": text,
                "Scored in": where or experiments,
                "Passed": f"{integer(group['passed'].sum())} of {integer(len(group))}",
                "Cells that did not pass (statistic)": missed or "none",
            }
        )
    return pd.DataFrame(rows)


def table_paper_design(e1p: pd.DataFrame) -> pd.DataFrame:
    """e1p at rho = 0 and 390 trades next to Table 2, Panel A (mean, sd in %)."""
    rows = []
    for estimator in TABLE2_ESTIMATORS:
        row = {"": estimator}
        for spread in (0.01, 0.03):
            ours = one(e1p, spread=spread, trades=MAIN_TRADES, rho=0.0, estimator=estimator)
            paper_mean, paper_sd = TABLE2_PANEL_A[spread][estimator]
            label = f"$S={short(100 * spread)}\\%$"
            row[f"{label} ours"] = f"{pct(ours['mean'], 2)} ({pct(ours['sd'], 2)})"
            row[f"{label} paper"] = f"{fmt(paper_mean, 2)} ({fmt(paper_sd, 2)})"
        rows.append(row)
    return pd.DataFrame(rows)


def write_tables(inputs: dict[str, pd.DataFrame], output_dir: Path) -> None:
    tables = {
        "splitting": (table_splitting(inputs["e1"]), "rrrrrrrrrr"),
        "rho_hat": (table_rho_hat(inputs["e1"]), "rrrrrrr"),
        "verdicts": (table_verdicts(inputs["verdicts"]), "p{0.3\\linewidth}llp{0.42\\linewidth}"),
        "paper_design": (table_paper_design(inputs["e1p"]), "lrrrr"),
    }
    for name, (df, column_format) in tables.items():
        path = output_dir / f"tab_{name}.tex"
        path.write_text(_tabular(df, column_format), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Figures.
# ---------------------------------------------------------------------------
def _style(estimator: str) -> dict:
    return {**ESTIMATOR_STYLES[estimator], "label": ESTIMATOR_LABELS[estimator]}


def fig_splitting_bias(e1: pd.DataFrame) -> plt.Figure:
    main = select(e1, trades=MAIN_TRADES)
    edge = main[main.estimator == "EDGE"].sort_values("rho")
    rho = edge["rho"].to_numpy()
    truth = 100 * edge["effective_spread_open_close_mean"].to_numpy()
    rho_b = edge["rho_b_realized_mean"].to_numpy()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for estimator in ("OHL", "CHL", "OHLC", "CHLO"):
        g = main[main.estimator == estimator].sort_values("rho")
        ax1.plot(g["rho"], 100 * g["mean"], linestyle="none", **_style(estimator))
    ax1.plot(rho, truth, "k--", lw=1, label=r"$S$ (what $x_1$ targets)")
    ax1.plot(rho, truth * np.sqrt(1 - rho_b), "k:", lw=1.5, label=r"$S\sqrt{1-\rho_b}$ (what $x_2$ targets)")
    ax1.set_title("(a) EDGE's four building blocks")

    for estimator in ("EDGE", "AR", "CS", "Roll", "spread_x1"):
        g = main[main.estimator == estimator].sort_values("rho")
        ax2.plot(g["rho"], 100 * g["mean"], linestyle="-", lw=0.8, **_style(estimator))
    ax2.plot(rho, [100 * predicted_spread(r) for _, r in edge.iterrows()], color="0.4",
             lw=3, alpha=0.35, label=r"prediction $S\sqrt{1-\bar w_2\rho_b}$")
    ax2.plot(rho, truth, "k--", lw=1, label=r"true spread $S$")
    ax2.set_title("(b) EDGE against its prediction and other estimators")

    for ax in (ax1, ax2):
        ax.set_xlabel(r"trade-sign autocorrelation $\rho$")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc="lower left")
    ax1.set_ylabel("mean estimate (%)")
    fig.tight_layout()
    return fig


def fig_rho_hat_vs_truth(trials: pd.DataFrame) -> plt.Figure:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for ax, trades, title in (
        (axes[0], MAIN_TRADES, f"(a) {MAIN_TRADES} trades per bar"),
        (axes[1], THIN_TRADES, f"(b) {THIN_TRADES} trades per bar"),
    ):
        g = select(trials, trades=trades)
        rhos = sorted(g["rho"].unique())
        data = [select(g, rho=float(r))["rho_hat"].dropna().to_numpy() for r in rhos]
        positions = [select(g, rho=float(r))["rho_b_realized"].mean() for r in rhos]
        ax.boxplot(data, positions=positions, widths=0.05, showfliers=False,
                   manage_ticks=False, patch_artist=True,
                   boxprops={"facecolor": "tab:blue", "alpha": 0.35},
                   medianprops={"color": "black"})
        ax.plot([-0.1, 0.9], [-0.1, 0.9], "k--", lw=1, label=r"$\hat\rho=\rho_b$")
        ax.set_xlim(-0.1, 0.9)
        ax.set_title(title)
        ax.set_xlabel(r"mean realized boundary correlation $\rho_b$")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc="upper left")
    axes[0].set_ylabel(r"$\hat\rho$ (box: quartiles; whiskers: 1.5 IQR)")
    fig.tight_layout()
    return fig


def _annotated_heatmap(ax, values: np.ndarray, rows: list, cols: list, cmap, norm,
                       text_fmt, fail: np.ndarray | None = None,
                       colors: np.ndarray | None = None):
    """Heatmap of `colors` (default: `values`), each cell labelled with its value."""
    shade = values if colors is None else colors
    image = ax.imshow(shade, cmap=cmap, norm=norm, aspect="auto", origin="lower")
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            v = values[i, j]
            weight = "bold" if fail is not None and fail[i, j] else "normal"
            r, g, b, _ = image.cmap(image.norm(shade[i, j]))
            ink = "white" if 0.299 * r + 0.587 * g + 0.114 * b < 0.5 else "black"
            ax.text(j, i, text_fmt(v), ha="center", va="center", fontsize=7.5,
                    fontweight=weight, color=ink)
    ax.set_xticks(range(len(cols)), [short(c) for c in cols])
    ax.set_yticks(range(len(rows)), [short(r) for r in rows])
    return image


def fig_reliability_trades(e1: pd.DataFrame) -> plt.Figure:
    trades = sorted(e1.trades.unique())
    rhos = sorted(e1.rho.unique())
    pred = np.full((len(rhos), len(trades)), np.nan)
    bias = np.full_like(pred, np.nan)
    for i, rho in enumerate(rhos):
        for j, t in enumerate(trades):
            pred[i, j] = abs(prediction_error(one(e1, estimator="EDGE", rho=float(rho), trades=int(t))))
            bias[i, j] = abs(one(e1, estimator="rho_hat", rho=float(rho), trades=int(t))["median_bias"])

    tol_pred = criteria.PREDICTION_MAX_REL_ERROR_S2
    tol_bias = criteria.RHO_HAT_MAX_ABS_MEDIAN_BIAS
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    panels = (
        (axes[0], pred, tol_pred,
         rf"(a) EDGE: $|$mean $\hat S^2$ / predicted $S^2-1|$ (tolerance {tol_pred:g})"),
        (axes[1], bias, tol_bias,
         rf"(b) $\hat\rho$: $|$median$(\hat\rho-\rho_b)|$ (tolerance {tol_bias:g})"),
    )
    min_trades = criteria.APPLICABLE_REGION["min_trades_per_bar"]
    first_in = next(j for j, t in enumerate(trades) if t >= min_trades)
    for ax, values, tol, title in panels:
        norm = LogNorm(vmin=max(np.nanmin(values), 1e-4), vmax=np.nanmax(values))
        image = _annotated_heatmap(ax, values, rhos, trades, "Reds", norm,
                                   lambda v: f"{v:.3f}", fail=values > tol,
                                   colors=np.maximum(values, 1e-4))
        ax.add_patch(Rectangle((-0.5, -0.5), first_in, len(rhos), fill=False,
                               hatch="//", edgecolor="0.5", lw=0))
        ax.axvline(first_in - 0.5, color="black", lw=1.5)
        ax.set_xlabel("trades per bar (left of the line: outside the pre-registered region)")
        ax.set_ylabel(r"$\rho$")
        ax.set_title(title, fontsize=9.5)
        fig.colorbar(image, ax=ax, fraction=0.046, pad=0.02)
    fig.suptitle("Bold: outside the tolerance", fontsize=9, y=0.02)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    return fig


def fig_reliability_precision(e6: pd.DataFrame) -> plt.Figure:
    rho6 = e6[e6.estimator == "rho_hat"]
    n_bars = sorted(rho6.n_bars.unique())
    ratios = sorted(rho6.spread_to_volatility.unique())
    sd = np.array([[one(rho6, n_bars=int(n), spread_to_volatility=float(r))["sd"]
                    for r in ratios] for n in n_bars])
    share = np.array([[one(rho6, n_bars=int(n), spread_to_volatility=float(r))["reliable_rate"]
                       for r in ratios] for n in n_bars])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    image = _annotated_heatmap(ax1, sd, n_bars, ratios, "viridis_r", LogNorm(),
                               lambda v: ">1" if v > 1 else f"{v:.3f}",
                               fail=sd > RELIABLE_MAX_RHO_SE)
    fig.colorbar(image, ax=ax1, fraction=0.046, pad=0.02)
    ax1.set_title(rf"(a) sd of $\hat\rho$ (bold: above {RELIABLE_MAX_RHO_SE:g})", fontsize=10)
    image = _annotated_heatmap(ax2, 100 * share, n_bars, ratios, "Blues", None,
                               lambda v: f"{v:.1f}")
    fig.colorbar(image, ax=ax2, fraction=0.046, pad=0.02)
    ax2.set_title(r"(b) % of trials that edge_diagnostics flags reliable", fontsize=10)
    for ax in (ax1, ax2):
        ax.set_xlabel(r"spread / per-bar volatility $S/\sigma$")
        ax.set_ylabel("bars in the sample $N$")
    fig.tight_layout()
    return fig


def fig_prob_thinning(e1b: pd.DataFrame) -> plt.Figure:
    rho_rows = e1b[e1b.estimator == "rho_hat"]
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    grid = np.geomspace(rho_rows.prob.min() * 0.8, 1.0, 200)
    ax.plot(grid, [boundary_rho_time(E1B_RHO, p) for p in grid], color="tab:blue", lw=1,
            label=rf'formula, "time": $E[\rho^\Delta]$ with $\rho={E1B_RHO:g}$')
    ax.axhline(E1B_RHO, color="tab:red", lw=1, label=rf'"trade": $\rho_b=\rho={E1B_RHO:g}$')
    ax.axhline(0.0, color="0.5", lw=1, label=r"$\rho=0$")
    for (rho, persistence), (style, shift) in {
        (E1B_RHO, "time"): ({"color": "tab:blue", "marker": "o"}, 1.0),
        (E1B_RHO, "trade"): ({"color": "tab:red", "marker": "s"}, 1.0),
        (0.0, "time"): ({"color": "0.4", "marker": "^"}, 1.12),  # drawn beside, not over
    }.items():
        g = select(rho_rows, rho=rho, persistence=persistence).sort_values("prob")
        ax.errorbar(g["prob"] * shift, g["median"], yerr=g["sd"], linestyle="none", capsize=3,
                    label=rf"median $\hat\rho$ $\pm$ sd, $\rho={rho:g}$, {persistence}", **style)
    ax.set_xscale("log")
    probs = sorted(rho_rows.prob.unique()) + [1.0]
    ax.set_xticks(probs, [short(p) for p in probs])
    ax.minorticks_off()
    ax.set_xlabel("probability that a minute has a trade")
    ax.set_ylabel(r"$\hat\rho$ and $\rho_b$")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.5, loc="center left")
    fig.tight_layout()
    return fig


def _svg(fig: plt.Figure) -> str:
    buffer = io.StringIO()
    fig.savefig(buffer, format="svg", metadata={"Date": None})
    text = buffer.getvalue()
    return text[text.index("<svg"):]  # drop the XML prolog and DOCTYPE


def save_figure(fig: plt.Figure, name: str, title: str, output_dir: Path) -> None:
    """fig_<name>.pdf for the report and fig_<name>.html for ChartBook."""
    fig.savefig(output_dir / f"fig_{name}.pdf", metadata={"CreationDate": None})
    page = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{html.escape(title)}</title>\n"
        "<style>body{font-family:sans-serif;margin:1em}svg{max-width:100%;height:auto}</style>\n"
        f"</head>\n<body>\n<h3>{html.escape(title)}</h3>\n{_svg(fig)}\n</body>\n</html>\n"
    )
    (output_dir / f"fig_{name}.html").write_text(page, encoding="utf-8", newline="\n")
    plt.close(fig)


FIGURE_TITLES = {
    "splitting_bias": "EDGE under order splitting: building blocks, prediction and competitors",
    "rho_hat_vs_truth": "rho_hat against the realized boundary correlation",
    "reliability_trades": "Reliability map: trades per bar x rho",
    "reliability_precision": "Reliability map: sample size x spread / volatility",
    "prob_thinning": "rho_hat when minutes without trades thin the market",
}


def write_figures(inputs: dict[str, pd.DataFrame], output_dir: Path) -> None:
    builders = {
        "splitting_bias": lambda: fig_splitting_bias(inputs["e1"]),
        "rho_hat_vs_truth": lambda: fig_rho_hat_vs_truth(inputs["e1_trials"]),
        "reliability_trades": lambda: fig_reliability_trades(inputs["e1"]),
        "reliability_precision": lambda: fig_reliability_precision(inputs["e6"]),
        "prob_thinning": lambda: fig_prob_thinning(inputs["e1b"]),
    }
    assert tuple(builders) == FIGURES
    for name, build in builders.items():
        save_figure(build(), name, FIGURE_TITLES[name], output_dir)


def main() -> None:
    matplotlib.use("Agg")  # files only; the notebook keeps its inline backend
    output_dir = Path(str(config("OUTPUT_DIR"))) / "extension"
    inputs = load_inputs(output_dir)
    write_figures(inputs, output_dir)
    write_tables(inputs, output_dir)
    write_macros(build_macros(inputs), output_dir / MACROS_FILE)
    print(f"Wrote {len(exhibit_paths(output_dir))} exhibit files to {output_dir}")


if __name__ == "__main__":
    main()
