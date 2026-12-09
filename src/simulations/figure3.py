"""
Reproduction of Ardia-Guidotti-Kroencke (2024), Figure 3: variance of
simulated monthly spread estimates as a function of the true bid-ask spread.

Paper design (Section 4.2, p. 7-8)
----------------------------------
- 10,000 simulated months per spread value;
- each month = 21 trading days;
- each day = 390 one-minute slots, every slot trades (``prob = 1``);
- daily volatility 3%, per-minute volatility 3% / sqrt(390);
- bid-ask spread on the x-axis (we scan 16 values from 0.5% to 8.0%);
- negative squared-spread estimates set to zero (Eq. 26);
- **8 estimators** on each simulated month: EDGE, AR, OHL, OHLC, GMM, CS,
  CHL, CHLO. Note the paper's Figure 3 uses GMM (Eq. 22 with identity
  weighting) in place of Roll — Roll is in Table 2 but not Figure 3.

Why GMM (identity) belongs in Figure 3 but not Table 2
------------------------------------------------------
Figure 3 highlights that EDGE's **efficient** weighting (variance-based
``w1 = Var[x2] / (Var[x1] + Var[x2])``) achieves uniformly minimum variance
across small and large spreads, dominating both OHL/CHL/OHLC/CHLO
individually and the equal-weight GMM combination that merely averages
them. Including GMM as a comparison line makes the efficient-weighting
point visible; replacing it with Roll would not.

Shared infrastructure
---------------------
Reuses ``simulations.simulator.simulate_ohlc`` and the paper-value constants
(``DAYS_PER_MONTH = 21``, ``TICKS_PER_DAY = 390``, ``DAILY_VOLATILITY = 0.03``,
``PANEL_A_PROB = 1.0``, ``TRIALS_DEFAULT = 2000``, ``TRIALS_FULL = 10000``)
that ``table2.py`` already uses. The spread grid is specific to Figure 3
and lives below as ``FIGURE3_SPREADS``.

Outputs (in ``_output/simulations/``)
-------------------------------------
- ``figure3.csv``: one row per (spread, estimator), columns
  ``(spread, estimator, mean, sd, n_valid, n_trials, seed)``;
- ``figure3.pdf``: the figure.

Run
---
    python src/simulations/figure3.py           # TRIALS_DEFAULT = 2,000
    python src/simulations/figure3.py --full    # TRIALS_FULL   = 10,000

``--full`` reproduces the paper's Figure 3 design exactly.
"""

# Shim so direct-script invocation (`python src/simulations/figure3.py`)
# finds sibling top-level modules; the imports below must come after the
# shim and therefore trip E402 (suppressed via per-file ignore in ruff.toml).
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

import argparse

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from estimators import (
    abdi_ranaldo,
    corwin_schultz,
    edge,
    edge_moments,
    gmm_identity,
    paper_spread,
)
from report_io import write_chart_html  # noqa: E402
from settings import config
from simulations.paper_values import (
    DAILY_VOLATILITY,
    DAYS_PER_MONTH,
    PANEL_A_PROB,
    TICKS_PER_DAY,
    TRIALS_DEFAULT,
    TRIALS_FULL,
)
from simulations.simulator import simulate_ohlc

DEFAULT_SEED = 2024

# Spread grid for Figure 3: 0.5%, 1.0%, 1.5%, ..., 8.0% (16 points).
# Dense enough to draw the smooth curves in the paper's figure, coarse enough
# that --full runs in minutes rather than hours. The five Table 2 spreads
# (0.5, 1, 3, 5, 8) are a subset so one can cross-check Panel A's sd column.
FIGURE3_SPREADS = tuple(round(x, 4) for x in np.arange(0.5, 8.5, 0.5) / 100.0)

# Estimators in the paper's Figure 3 legend. Order matches the paper's
# legend and is what the plotting code iterates over.
FIGURE3_ESTIMATORS = ("EDGE", "AR", "OHL", "OHLC", "GMM", "CS", "CHL", "CHLO")


def _dge_spread(dge_per_bar: np.ndarray) -> float:
    """Collapse a per-bar DGE s2 series into a monthly spread (paper Eq. 26).

    Same convention ``table2.monthly_estimates`` uses: mean across bars,
    then ``sqrt(max(·, 0))``. Duplicated here (not imported from
    ``table2.py``) because ``table2._dge_spread`` is a private helper and
    we do not want Figure 3 to depend on Table 2's import order.
    """
    mean_s2 = float(np.nanmean(dge_per_bar))
    if np.isnan(mean_s2):
        return mean_s2
    return float(np.sqrt(max(mean_s2, 0.0)))


def monthly_estimates(df: pd.DataFrame) -> dict:
    """All eight Figure 3 estimates on one month's OHLC frame.

    EDGE, OHL, CHL, OHLC, CHLO, AR, CS follow the same conventions as
    ``table2.monthly_estimates``. The eighth is GMM (identity weighting;
    paper Eq. 22 with W = I), which replaces Roll in Figure 3 (Roll is not
    in the paper's Figure 3 legend; see module docstring).
    """
    o, h, low, c = df.Open, df.High, df.Low, df.Close
    moments = edge_moments(o, h, low, c)
    return {
        "EDGE": paper_spread(edge(o, h, low, c, sign=True)),
        "OHL": _dge_spread(moments.ohl),
        "CHL": _dge_spread(moments.chl),
        "OHLC": _dge_spread(moments.ohlc),
        "CHLO": _dge_spread(moments.chlo),
        "AR": abdi_ranaldo(o, h, low, c),
        "CS": paper_spread(corwin_schultz(o, h, low, c, overnight_adjust=True)),
        "GMM": paper_spread(gmm_identity(o, h, low, c, sign=True)),
    }


def run_cell(
    *, spread: float, n_trials: int, rng: np.random.Generator
) -> pd.DataFrame:
    """Run n_trials months at one spread value. Returns one row per trial."""
    rows = []
    for _ in range(n_trials):
        df = simulate_ohlc(
            n=DAYS_PER_MONTH,
            trades=TICKS_PER_DAY,
            prob=PANEL_A_PROB,  # Figure 3 is frequent-trading only
            spread=spread,
            volatility=DAILY_VOLATILITY,
            rng=rng,
        )
        rows.append(monthly_estimates(df))
    return pd.DataFrame(rows, columns=list(FIGURE3_ESTIMATORS))


def summarise(trials: pd.DataFrame) -> pd.DataFrame:
    """(Mean, Sd, N_valid) frame for one spread. Mean/Sd in percent.

    ``N_valid`` is the count of non-NaN trials per estimator, so a silent
    drop (edge() undefined on a short sample, etc.) becomes visible.
    ``ddof=1`` is the unbiased sample standard deviation; at n = 10,000
    the bias between ``ddof=0`` and ``ddof=1`` is negligible for the plot.
    """
    summary = pd.DataFrame(
        {
            "Mean": trials.mean(axis=0) * 100,
            "Sd": trials.std(axis=0, ddof=1) * 100,
            "N_valid": trials.notna().sum(axis=0),
        }
    )
    return summary.reindex(list(FIGURE3_ESTIMATORS))


def run_figure3(*, n_trials: int, seed: int = DEFAULT_SEED) -> pd.DataFrame:
    """Run the full ``spreads x estimators`` grid; one tidy row per cell."""
    rng = np.random.default_rng(seed)
    rows = []
    for s in FIGURE3_SPREADS:
        summary = summarise(run_cell(spread=s, n_trials=n_trials, rng=rng))
        for est in FIGURE3_ESTIMATORS:
            rows.append(
                dict(
                    spread=s,
                    estimator=est,
                    mean=float(summary.loc[est, "Mean"]),
                    sd=float(summary.loc[est, "Sd"]),
                    n_valid=int(summary.loc[est, "N_valid"]),
                    n_trials=n_trials,
                    seed=seed,
                )
            )
    return pd.DataFrame(rows)


# Markers / linestyles roughly follow the paper's figure to aid cross-reading.
_ESTIMATOR_STYLE = {
    "EDGE":  dict(color="#1f77b4", marker="o",  linestyle="-"),
    "AR":    dict(color="#ff7f0e", marker="^",  linestyle="-"),
    "OHL":   dict(color="#d62728", marker="x",  linestyle="--"),
    "OHLC":  dict(color="#9467bd", marker="d",  linestyle="--"),
    "GMM":   dict(color="#2ca02c", marker="*",  linestyle=":"),
    "CS":    dict(color="#8c564b", marker="s",  linestyle="-"),
    "CHL":   dict(color="#e377c2", marker="x",  linestyle=":"),
    "CHLO":  dict(color="#7f7f7f", marker="d",  linestyle=":"),
}


def draw_figure3(ax, results: pd.DataFrame) -> None:
    """Plot sd vs spread for all eight estimators onto ``ax``."""
    for name in FIGURE3_ESTIMATORS:
        sub = results[results.estimator == name].sort_values("spread")
        style = _ESTIMATOR_STYLE[name]
        ax.plot(sub.spread * 100, sub.sd, label=name, markersize=5, **style)
    ax.set_xlabel("Bid-Ask Spread (%)")
    ax.set_ylabel("Standard Deviation")
    ax.set_title(
        "Figure 3 reproduction: variance of simulated monthly spread estimates"
    )
    ax.grid(alpha=0.3)
    ax.legend(ncol=2, loc="upper left", fontsize=9)


def make_figure(results: pd.DataFrame, output_path: Path) -> None:
    """Draw the paper's Figure 3 and save it as a PDF to ``output_path``."""
    fig, ax = plt.subplots(figsize=(9, 5))
    draw_figure3(ax, results)
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    write_chart_html(fig, output_path.with_suffix(".html"))
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full",
        action="store_true",
        help=(
            f"Run the paper's design ({TRIALS_FULL:,} trials per spread). "
            f"Default is {TRIALS_DEFAULT:,}."
        ),
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    n_trials = TRIALS_FULL if args.full else TRIALS_DEFAULT

    output_dir = Path(str(config("OUTPUT_DIR"))) / "simulations"
    output_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"Figure 3: {n_trials:,} trials x {len(FIGURE3_SPREADS)} spreads "
        f"({FIGURE3_SPREADS[0] * 100:.1f}%-{FIGURE3_SPREADS[-1] * 100:.1f}%) "
        f"x {DAYS_PER_MONTH} days x {TICKS_PER_DAY} minutes/day"
    )
    results = run_figure3(n_trials=n_trials, seed=args.seed)
    results.to_csv(output_dir / "figure3.csv", index=False)
    make_figure(results, output_dir / "figure3.pdf")
    print(f"Wrote figure3.csv and figure3.pdf to {output_dir}")


if __name__ == "__main__":
    main()
