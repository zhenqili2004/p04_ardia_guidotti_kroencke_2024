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
from simulations.figure3 import FIGURE3_ESTIMATORS, FIGURE3_SPREADS
from simulations.paper_values import (
    DAILY_VOLATILITY,
    DAYS_PER_MONTH,
    PANEL_A_PROB,
    PANEL_B_PROB,
    SPREADS,
    TABLE2_ESTIMATORS,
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


def build_macros(table2: pd.DataFrame, figure3: pd.DataFrame) -> dict[str, str]:
    """Collect every macro the report cites, as ``{name: value_string}``."""
    n_trials = int(table2.n_trials.iloc[0])
    n_trials_fig3 = int(figure3.n_trials.iloc[0])

    # Headline cells the prose points at (percent, two decimals).
    edge_a_low = _mean(table2, "A", 0.005, "EDGE")
    edge_a_high = _mean(table2, "A", 0.08, "EDGE")
    roll_a_low = _mean(table2, "A", 0.005, "Roll")
    cs_b_low = _mean(table2, "B", 0.005, "CS")

    # EDGE sd under frequent trading at the five Table 2 spreads, to show the
    # near-flat sd that Figure 3 also displays.
    edge_sd_a = {s: _sd(table2, "A", s, "EDGE") for s in SPREADS}

    # Figure 3 sd at S=1% for every estimator, the paper's "typical" spread.
    fig3_sd_at_1pct = {
        name: _figure3_sd(figure3, 0.01, name) for name in FIGURE3_ESTIMATORS
    }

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
        "TableTwoNSpreads": f"{len(SPREADS)}",
        "TableTwoSpreadMinPct": f"{100 * SPREADS[0]:.2f}",
        "TableTwoSpreadMaxPct": f"{100 * SPREADS[-1]:.2f}",
        "TableTwoNEstimators": f"{len(TABLE2_ESTIMATORS)}",
        "TableTwoTrials": f"{n_trials:,}",

        # Table 2 headline cells (percent, two decimals).
        "TableTwoEdgeMeanALow": f"{edge_a_low:.2f}",
        "TableTwoEdgeMeanAHigh": f"{edge_a_high:.2f}",
        "TableTwoRollMeanALow": f"{roll_a_low:.2f}",
        "TableTwoCsMeanBLow": f"{cs_b_low:.2f}",

        # Figure 3 design.
        "FigureThreeNSpreads": f"{len(FIGURE3_SPREADS)}",
        "FigureThreeSpreadMinPct": f"{100 * FIGURE3_SPREADS[0]:.1f}",
        "FigureThreeSpreadMaxPct": f"{100 * FIGURE3_SPREADS[-1]:.1f}",
        "FigureThreeNEstimators": f"{len(FIGURE3_ESTIMATORS)}",
        "FigureThreeTrials": f"{n_trials_fig3:,}",

        # Figure 3 at S=1%: EDGE's and GMM's sd, to pin EDGE's efficient-
        # weighting gain relative to the equal-weight GMM baseline.
        "FigureThreeEdgeSdAtOnePct": f"{fig3_sd_at_1pct['EDGE']:.3f}",
        "FigureThreeGmmSdAtOnePct": f"{fig3_sd_at_1pct['GMM']:.3f}",
        "FigureThreeOhlSdAtOnePct": f"{fig3_sd_at_1pct['OHL']:.3f}",
    }

    # EDGE sd at every Table 2 spread (percent, three decimals): a fine-grained
    # pin so the report can quote the near-flat sd curve.
    for s, sd in edge_sd_a.items():
        key = f"TableTwoEdgeSdAPctS{int(100 * s * 100):03d}"  # e.g. S050 for 0.5%
        macros[key] = f"{sd:.3f}"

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
    macros = build_macros(table2, figure3)
    write_macros(macros, output_dir / MACROS_FILE)
    print(f"Wrote {len(macros)} macros to {output_dir / MACROS_FILE}")


if __name__ == "__main__":
    main()
