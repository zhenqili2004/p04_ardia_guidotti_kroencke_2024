"""
Write the LaTeX macros for the Table 2 and Figure 3 report section.

Every number that ``reports/simulations.tex`` cites in prose comes from this
script, so no statistic is typed by hand. Modelled on
``src/extension/make_exhibits.py``'s macros block.

Run
---
    python src/simulations/make_macros.py

Reads
-----
- ``_output/simulations/table2.csv``
- ``_output/simulations/figure3.csv``
- ``_output/simulations/figure2.csv``

Writes
------
- ``_output/simulations/simulations_macros.tex``
"""

# Shim so direct-script invocation finds the sibling top-level modules; the
# imports below must come after the shim and therefore trip E402 (suppressed
# via per-file ignore in ruff.toml).
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

import pandas as pd

from settings import config
from simulations.figure2 import (
    AR_NEAR_TRUTH_FROM_TRADES_PER_DAY,
    AR_NEAR_TRUTH_THRESHOLD_PCT,
    FIGURE2_BARS_DEFAULT,
    FIGURE2_ESTIMATORS,
    FIGURE2_SPREAD,
    FIGURE2_TRADES_PER_DAY,
)
from simulations.figure3 import FIGURE3_ESTIMATORS, FIGURE3_SPREADS
from simulations.paper_values import (
    DAILY_VOLATILITY,
    DAYS_PER_MONTH,
    FIGURE2_CS_PAPER_ESTIMATE_AT_HUNDRED_TRADES_PCT,
    FIGURE2_CS_PAPER_ZERO_BELOW_TRADES_PER_DAY,
    PANEL_A_PROB,
    PANEL_B_PROB,
    SPREADS,
    TICKS_PER_DAY,
    TRIALS_FULL,
)

MACROS_FILE = "simulations_macros.tex"


def _mean(table2: pd.DataFrame, panel: str, spread: float, estimator: str) -> float:
    """Return the mean cell at ``(panel, spread, estimator)`` in Table 2 (percent)."""
    sub = table2[
        (table2.panel == panel)
        & (table2.estimator == estimator)
        & (abs(table2.spread - spread) < 1e-9)
    ]
    return float(sub["mean"].iloc[0])


def _sd(table2: pd.DataFrame, panel: str, spread: float, estimator: str) -> float:
    sub = table2[
        (table2.panel == panel)
        & (table2.estimator == estimator)
        & (abs(table2.spread - spread) < 1e-9)
    ]
    return float(sub["sd"].iloc[0])


def _figure3_sd(figure3: pd.DataFrame, spread: float, estimator: str) -> float:
    sub = figure3[
        (figure3.estimator == estimator) & (abs(figure3.spread - spread) < 1e-9)
    ]
    return float(sub["sd"].iloc[0])


def _figure2_estimate(
    figure2: pd.DataFrame, trades_per_day: int, estimator: str
) -> float:
    """Figure 2 estimated spread at ``(trades_per_day, estimator)`` (proportion)."""
    sub = figure2[
        (figure2.estimator == estimator)
        & (figure2.trades_per_day == trades_per_day)
    ]
    return float(sub["estimate"].iloc[0])


def _figure2_edge_max_abs_err_pct(figure2: pd.DataFrame) -> float:
    """Max |EDGE - true| across the 12 frequencies, in percentage points.

    Pins the paper's claim (p. 6) that EDGE ``produces unbiased estimates
    regardless of the number of trades'': at the paper's 210,000-bar
    design, EDGE is within a tenth of a percentage point of the true
    spread at every frequency.
    """
    edge = figure2[figure2.estimator == "EDGE"]
    return float((edge["estimate"] - FIGURE2_SPREAD).abs().max() * 100)


def _figure2_cs_zero_through_trades_per_day(figure2: pd.DataFrame) -> int:
    """Largest trades/day at which CS is floored to exactly zero.

    The paper (p. 6) observes that CS ``returns an estimate of zero in the
    simulations that use less than ten trades per day''. In our run, the
    floor extends slightly past that endpoint; the exact cutoff is pinned
    here so prose and tests stay in sync on a rerun.
    """
    cs = figure2[figure2.estimator == "CS"].sort_values("trades_per_day")
    zero = cs[cs["estimate"] == 0.0]
    assert not zero.empty, "CS is not zero at any frequency in figure2.csv"
    return int(zero["trades_per_day"].max())


def _signed_pct(value: float, decimals: int = 2) -> str:
    """Format a percentage-point delta as a signed string ($-$0.07 / $+$0.07).

    Matches ``extension.make_exhibits.signed_pct``'s LaTeX minus-sign
    convention so direction in the prose is unambiguous.
    """
    rounded = round(value, decimals)
    if rounded == 0:
        return f"0.{'0' * decimals}"
    if rounded < 0:
        return f"$-${abs(rounded):.{decimals}f}"
    return f"$+${rounded:.{decimals}f}"


def _gmm_crossing(figure3: pd.DataFrame) -> tuple[float, float, float]:
    """Spread range (first, last) over which GMM sd < EDGE sd, and the
    largest percentage shortfall of GMM vs EDGE over that range.

    "GMM dips below EDGE in the middle range" is consistent with the paper's
    observation (Ardia et al. 2024, p. 7, which calls the variances of GMM
    and EDGE "roughly the same" there); we compute the range and the depth
    from ``figure3.csv`` so the report prose stays accurate on a rerun.
    """
    wide = figure3.pivot(index="spread", columns="estimator", values="sd")
    below = wide["GMM"] < wide["EDGE"]
    assert below.any(), "GMM never dips below EDGE in the current figure3.csv"
    spreads_below = wide.index[below]
    shortfall_pct = 100 * (wide["EDGE"] - wide["GMM"]) / wide["EDGE"]
    return (
        float(spreads_below.min()),
        float(spreads_below.max()),
        float(shortfall_pct[below].max()),
    )


def build_macros(
    table2: pd.DataFrame, figure3: pd.DataFrame, figure2: pd.DataFrame
) -> dict[str, str]:
    """Collect every macro the report cites, as ``{name: value_string}``."""
    n_trials = int(table2.n_trials.iloc[0])
    n_trials_fig3 = int(figure3.n_trials.iloc[0])

    # Headline cells the prose points at (percent, two decimals).
    edge_a_low = _mean(table2, "A", 0.005, "EDGE")
    edge_a_high = _mean(table2, "A", 0.08, "EDGE")
    roll_a_low = _mean(table2, "A", 0.005, "Roll")
    cs_b_low = _mean(table2, "B", 0.005, "CS")

    # Signed deltas from the true spread at Panel A S=0.5% (percentage
    # points): these replace the hand-written "biased upward / downward"
    # claim in the prose, so the direction stays correct on a rerun.
    edge_off_a_low = edge_a_low - 100 * 0.005
    roll_off_a_low = roll_a_low - 100 * 0.005

    # Figure 3 sd at S=1% for every estimator, the paper's "typical" spread.
    fig3_sd_at_1pct = {
        name: _figure3_sd(figure3, 0.01, name) for name in FIGURE3_ESTIMATORS
    }

    # Ratios to EDGE at S=1% (two decimals) so the prose can say "x1.42"
    # rather than the less specific "roughly double".
    ohl_over_edge_1pct = fig3_sd_at_1pct["OHL"] / fig3_sd_at_1pct["EDGE"]
    gmm_over_edge_1pct = fig3_sd_at_1pct["GMM"] / fig3_sd_at_1pct["EDGE"]

    # Figure 3 sd at S=0.5% for GMM, OHLC and CHLO: pins the "GMM does not
    # beat every DGE at the smallest spreads" claim in the prose.
    gmm_sd_at_half = _figure3_sd(figure3, 0.005, "GMM")
    ohlc_sd_at_half = _figure3_sd(figure3, 0.005, "OHLC")
    chlo_sd_at_half = _figure3_sd(figure3, 0.005, "CHLO")

    # Spread range over which GMM sits below EDGE, and the depth of that dip.
    gmm_low_pct, gmm_high_pct, gmm_max_shortfall_pct = _gmm_crossing(figure3)

    macros: dict[str, str] = {
        # Design constants (also live in paper_values.py; written here too so
        # the report prose can \input them without importing Python).
        "SimDaysPerMonth": f"{DAYS_PER_MONTH}",
        "SimTicksPerDay": f"{TICKS_PER_DAY}",
        "SimDailyVolatilityPct": f"{100 * DAILY_VOLATILITY:.0f}",
        "SimPanelAProb": f"{PANEL_A_PROB:g}",
        "SimPanelBProb": f"{PANEL_B_PROB:g}",
        "SimPanelBObservedTradesPerDay": f"{PANEL_B_PROB * TICKS_PER_DAY:.1f}",
        "SimTrialsDefault": f"{n_trials:,}",
        "SimTrialsFull": f"{TRIALS_FULL:,}",

        # Table 2 design.
        "TableTwoSpreadMinPct": f"{100 * SPREADS[0]:.2f}",
        "TableTwoSpreadMaxPct": f"{100 * SPREADS[-1]:.2f}",
        "TableTwoTrials": f"{n_trials:,}",

        # Table 2 headline cells (percent, two decimals).
        "TableTwoEdgeMeanALow": f"{edge_a_low:.2f}",
        "TableTwoEdgeMeanAHigh": f"{edge_a_high:.2f}",
        "TableTwoRollMeanALow": f"{roll_a_low:.2f}",
        "TableTwoCsMeanBLow": f"{cs_b_low:.2f}",
        "TableTwoEdgeOffALowPct": _signed_pct(edge_off_a_low),
        "TableTwoRollOffALowPct": _signed_pct(roll_off_a_low),

        # Figure 3 design.
        "FigureThreeNSpreads": f"{len(FIGURE3_SPREADS)}",
        "FigureThreeSpreadMinPct": f"{100 * FIGURE3_SPREADS[0]:.1f}",
        "FigureThreeSpreadMaxPct": f"{100 * FIGURE3_SPREADS[-1]:.1f}",
        "FigureThreeNEstimators": f"{len(FIGURE3_ESTIMATORS)}",
        "FigureThreeTrials": f"{n_trials_fig3:,}",

        # Figure 3 at S=1%: EDGE's and GMM's sd and their ratios to EDGE.
        "FigureThreeEdgeSdAtOnePct": f"{fig3_sd_at_1pct['EDGE']:.3f}",
        "FigureThreeGmmSdAtOnePct": f"{fig3_sd_at_1pct['GMM']:.3f}",
        "FigureThreeOhlSdAtOnePct": f"{fig3_sd_at_1pct['OHL']:.3f}",
        "FigureThreeOhlOverEdgeAtOnePct": f"{ohl_over_edge_1pct:.2f}",
        "FigureThreeGmmOverEdgeAtOnePct": f"{gmm_over_edge_1pct:.2f}",

        # GMM-crosses-below-EDGE middle range (paper, p. 7).
        "FigureThreeGmmBelowEdgeStartPct": f"{100 * gmm_low_pct:.1f}",
        "FigureThreeGmmBelowEdgeEndPct": f"{100 * gmm_high_pct:.1f}",
        "FigureThreeGmmMaxShortfallPct": f"{gmm_max_shortfall_pct:.1f}",

        # Figure 3 sd at S=0.5% for the "GMM does not beat every DGE at the
        # smallest spreads" claim in the prose (Jimmy's #30 follow-up review).
        "FigureThreeGmmSdAtHalfPct": f"{gmm_sd_at_half:.3f}",
        "FigureThreeOhlcSdAtHalfPct": f"{ohlc_sd_at_half:.3f}",
        "FigureThreeChloSdAtHalfPct": f"{chlo_sd_at_half:.3f}",

        # Figure 2 design (paper's single-series, Section 4.2).
        "FigureTwoNTradesPerDay": f"{len(FIGURE2_TRADES_PER_DAY)}",
        "FigureTwoTradesMin": f"{FIGURE2_TRADES_PER_DAY[0]}",
        "FigureTwoTradesMax": f"{FIGURE2_TRADES_PER_DAY[-1]}",
        "FigureTwoNEstimators": f"{len(FIGURE2_ESTIMATORS)}",
        "FigureTwoFixedSpreadPct": f"{100 * FIGURE2_SPREAD:.2f}",
        "FigureTwoNBars": f"{FIGURE2_BARS_DEFAULT:,}",
        "FigureTwoNMonths": f"{FIGURE2_BARS_DEFAULT // DAYS_PER_MONTH:,}",

        # Figure 2 paper-aligned claims (p. 6): EDGE is unbiased at every
        # frequency; CS is floored to zero at low frequency and rises to
        # 1% at the dense end; AR is ``significantly biased'' at low
        # frequency (the paper gives no exact figure; the 0.31% below is
        # our own value, drawn from the current CSV).
        "FigureTwoEdgeMaxAbsErrPct": (
            f"{_figure2_edge_max_abs_err_pct(figure2):.2f}"
        ),
        "FigureTwoCsEstimateAtOneTradePct": (
            f"{100 * _figure2_estimate(figure2, 1, 'CS'):.2f}"
        ),
        "FigureTwoCsZeroThroughTradesPerDay": (
            f"{_figure2_cs_zero_through_trades_per_day(figure2)}"
        ),
        "FigureTwoHundredTradesPerDay": "100",
        "FigureTwoCsEstimateAtHundredTradesPct": (
            f"{100 * _figure2_estimate(figure2, 100, 'CS'):.2f}"
        ),
        # Paper's own values for CS at the same two reference points, so
        # the prose can compare our run against the paper directly. The
        # numbers live in ``paper_values.py`` (project convention for
        # transcribed paper values); this block just surfaces them to
        # the LaTeX layer.
        "FigureTwoCsPaperZeroBelowTradesPerDay": (
            f"{FIGURE2_CS_PAPER_ZERO_BELOW_TRADES_PER_DAY}"
        ),
        "FigureTwoCsPaperEstimateAtHundredTradesPct": (
            f"{FIGURE2_CS_PAPER_ESTIMATE_AT_HUNDRED_TRADES_PCT:.2f}"
        ),
        "FigureTwoCsEstimateAtMaxTradesPct": (
            f"{100 * _figure2_estimate(figure2, 390, 'CS'):.2f}"
        ),
        "FigureTwoArEstimateAtOneTradePct": (
            f"{100 * _figure2_estimate(figure2, 1, 'AR'):.2f}"
        ),
        # Our own convergence thresholds for AR (not from the paper;
        # it says only that all three estimators are unbiased at 390
        # trades per day, p. 6). Numbers live in ``figure2.py`` so the
        # prose macro here and the claim test
        # (``test_report_claim_figure2_ar_near_truth_from_fifty_trades_per_day``)
        # read from one source.
        "FigureTwoArNearTruthThresholdPct": f"{AR_NEAR_TRUTH_THRESHOLD_PCT:.2f}",
        "FigureTwoArNearTruthFromTradesPerDay": f"{AR_NEAR_TRUTH_FROM_TRADES_PER_DAY}",
    }

    return macros


def write_macros(macros: dict[str, str], output_path: Path) -> None:
    """Write ``macros`` as ``\\newcommand{\\<name>}{<value>}`` lines."""
    lines = [
        "% Auto-generated by src/simulations/make_macros.py.",
        "% Do not edit: rerun `doit simulations_macros` instead.",
    ]
    lines += [f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in macros.items()]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    output_dir = Path(str(config("OUTPUT_DIR"))) / "simulations"
    table2 = pd.read_csv(output_dir / "table2.csv")
    figure3 = pd.read_csv(output_dir / "figure3.csv")
    figure2 = pd.read_csv(output_dir / "figure2.csv")
    macros = build_macros(table2, figure3, figure2)
    write_macros(macros, output_dir / MACROS_FILE)
    print(f"Wrote {len(macros)} macros to {output_dir / MACROS_FILE}")


if __name__ == "__main__":
    main()
