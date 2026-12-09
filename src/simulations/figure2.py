"""
Reproduction of Ardia-Guidotti-Kroencke (2024), Figure 2: estimated spread
as a function of trading frequency.

Paper design (Section 4.2, p. 7; caption p. 7)
----------------------------------------------
For each probability `prob` on an 8-point log-spaced grid of trades per day
(1, 5, 10, 20, 50, 100, 200, 390), simulate **one** 210,000-day OHLC series
(10,000 months x 21 days) with a fixed 1% true spread and 3% daily
volatility, then compute one spread estimate per estimator from that whole
series. The paper's Figure 2 plots the estimate against trades per day.

Weijie's PR #13 follow-up review (and reaffirmed on PR #24) flagged why
`monte_carlo.py`'s average-of-short-trials design is **not** a substitute
for this single-series design:

    "Averaging estimates from short samples is not equivalent to
    estimating once from their combined observations: estimated weights,
    finite-sample effects and final truncation are nonlinear. More trials
    reduce simulation noise but do not remove that distinction."

So this module is a *separate* pipeline from ``monte_carlo.py``.
``monte_carlo.py`` is the finite-sample bias/RMSE course experiment; this
file is the paper-faithful Figure 2.

Estimators (paper + Weijie-exact)
---------------------------------
The paper plots EDGE, AR and CS. Roll is an explicit extra comparison (not
in the paper's Figure 2 but useful as a well-known baseline, labelled as
such in the legend). EDGE and CS apply the paper's Eq. 26 zero-floor via
``paper_spread``; CS uses the overnight adjustment.

Shared infrastructure
---------------------
Reuses ``simulations.simulator.simulate_ohlc`` and the paper-value
constants ``DAYS_PER_MONTH = 21``, ``TICKS_PER_DAY = 390``,
``DAILY_VOLATILITY = 0.03`` that ``table2.py`` and ``figure3.py`` also use.
The trades-per-day grid and the fixed 1% spread are specific to Figure 2.

Outputs (in ``_output/simulations/``)
-------------------------------------
- ``figure2.csv``: one row per (prob, estimator), columns
  ``(prob, trades_per_day, estimator, estimate, true_spread, bias_pct, n_bars, seed)``.
- ``figure2.pdf``: the figure.

Run
---
    python src/simulations/figure2.py           # BARS_DEFAULT = 2,100  (~5 s)
    python src/simulations/figure2.py --full    # BARS_FULL = 210,000   (~15-20 min)

``--full`` reproduces the paper's Figure 2 design exactly (10,000 months x
21 days per frequency).
"""

# Shim so direct-script invocation (`python src/simulations/figure2.py`)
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
    paper_spread,
    roll,
)
from settings import config
from simulations.paper_values import (
    DAILY_VOLATILITY,
    DAYS_PER_MONTH,
    TICKS_PER_DAY,
)
from simulations.simulator import simulate_ohlc

DEFAULT_SEED = 2024

# The paper's Figure 2 scans 12 log-spaced trades-per-day points from 1 to
# 390 (both endpoints required by Weijie's PR #13 review). The intermediate
# grid is chosen to match the marker density visible in the paper's Figure 2
# (Ardia, Guidotti & Kroencke 2024, p. 7).
FIGURE2_TRADES_PER_DAY = (1, 2, 3, 5, 7, 10, 15, 25, 50, 100, 200, 390)
FIGURE2_PROBS = tuple(t / TICKS_PER_DAY for t in FIGURE2_TRADES_PER_DAY)

# Fixed true spread for the whole figure (paper's representative level;
# same as Table 2 column 2 and Figure 3's demo cell).
FIGURE2_SPREAD = 0.01

# Estimators plotted. Paper plots EDGE, AR and CS; Roll is an explicit
# extra comparison, as Weijie's PR #13 review requested.
FIGURE2_ESTIMATORS = ("EDGE", "AR", "CS", "Roll")

# Series length. DEFAULT is a CI-friendly scale (~5 s end-to-end) that
# still makes the pipeline exercisable; FULL is the paper's design.
FIGURE2_BARS_DEFAULT = 100 * DAYS_PER_MONTH    # 2,100
FIGURE2_BARS_FULL = 10_000 * DAYS_PER_MONTH    # 210,000


def _estimate_series(df: pd.DataFrame) -> dict:
    """Apply the 4 Figure 2 estimators once to a (potentially long) OHLC frame.

    Unlike ``figure3.monthly_estimates`` (per-month), this routine runs each
    estimator on the whole series handed in: the paper's single-series
    design for Figure 2. The estimator functions don't care about series
    length -- they take four price arrays and return a scalar spread.
    """
    o, h, low, c = df.Open, df.High, df.Low, df.Close
    return {
        "EDGE": paper_spread(edge(o, h, low, c, sign=True)),
        "AR": abdi_ranaldo(o, h, low, c),
        "CS": paper_spread(corwin_schultz(o, h, low, c, overnight_adjust=True)),
        "Roll": roll(o, h, low, c),
    }


# Per-estimator convention string, persisted with the output so a reader of
# figure2.csv can see exactly which paper convention produced each cell
# without having to open the source (Weijie's PR #13 review asked for the
# convention to be persisted alongside the other design columns).
ESTIMATOR_CONVENTIONS = {
    "EDGE": "paper_spread(edge(sign=True))",
    "AR": "abdi_ranaldo(default)",
    "CS": "paper_spread(corwin_schultz(overnight_adjust=True))",
    "Roll": "roll(default)",
}


def run_cell(
    *, prob: float, n_bars: int, rng: np.random.Generator
) -> dict:
    """Simulate one ``n_bars``-day series at ``prob`` and apply the 4 estimators."""
    df = simulate_ohlc(
        n=n_bars,
        trades=TICKS_PER_DAY,
        prob=prob,
        spread=FIGURE2_SPREAD,
        volatility=DAILY_VOLATILITY,
        rng=rng,
    )
    return _estimate_series(df)


def run_figure2(*, n_bars: int, seed: int = DEFAULT_SEED) -> pd.DataFrame:
    """Run the full ``probs x estimators`` grid; one tidy row per cell."""
    rng = np.random.default_rng(seed)
    rows = []
    for prob, tpd in zip(FIGURE2_PROBS, FIGURE2_TRADES_PER_DAY):
        estimates = run_cell(prob=prob, n_bars=n_bars, rng=rng)
        for name in FIGURE2_ESTIMATORS:
            est = float(estimates[name]) if estimates[name] is not None else float("nan")
            rows.append(
                dict(
                    prob=prob,
                    trades_per_day=tpd,
                    slots_per_day=TICKS_PER_DAY,
                    estimator=name,
                    convention=ESTIMATOR_CONVENTIONS[name],
                    estimate=est,
                    true_spread=FIGURE2_SPREAD,
                    bias_pct=(est - FIGURE2_SPREAD) * 100,
                    n_bars=n_bars,
                    seed=seed,
                )
            )
    return pd.DataFrame(rows)


# Marker / linestyle per estimator (shared with Figure 3's convention where
# the estimator overlaps, so the two figures read consistently).
_ESTIMATOR_STYLE = {
    "EDGE": dict(color="#1f77b4", marker="o", linestyle="-"),
    "AR":   dict(color="#ff7f0e", marker="^", linestyle="-"),
    "CS":   dict(color="#8c564b", marker="s", linestyle="-"),
    "Roll": dict(color="#2ca02c", marker="x", linestyle="--"),
}


def draw_figure2(ax, results: pd.DataFrame) -> None:
    """Plot estimated spread vs trades/day for the 4 Figure 2 estimators."""
    for name in FIGURE2_ESTIMATORS:
        sub = results[results.estimator == name].sort_values("trades_per_day")
        style = _ESTIMATOR_STYLE[name]
        label = name if name != "Roll" else "Roll (extra)"
        ax.plot(
            sub.trades_per_day, sub.estimate * 100, label=label,
            markersize=5, **style,
        )
    # Horizontal line at the true 1% so convergence is visible.
    ax.axhline(
        FIGURE2_SPREAD * 100, color="black", linestyle=":", linewidth=1,
        label=f"True spread ({FIGURE2_SPREAD * 100:.1f}%)",
    )
    ax.set_xscale("log")
    ax.set_xlabel("Average trades per day (log scale)")
    ax.set_ylabel("Estimated spread (%)")
    ax.set_title(
        "Figure 2 reproduction: estimated spread vs trading frequency"
    )
    ax.grid(alpha=0.3, which="both")
    ax.legend(loc="best", fontsize=9)


def make_figure(results: pd.DataFrame, output_path: Path) -> None:
    """Draw Figure 2 and save as PDF to ``output_path``."""
    fig, ax = plt.subplots(figsize=(9, 5))
    draw_figure2(ax, results)
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full",
        action="store_true",
        help=(
            f"Run the paper's design ({FIGURE2_BARS_FULL:,} bars per "
            f"frequency; ~15-20 minutes). Default is "
            f"{FIGURE2_BARS_DEFAULT:,} bars (~5 seconds)."
        ),
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    n_bars = FIGURE2_BARS_FULL if args.full else FIGURE2_BARS_DEFAULT

    output_dir = Path(str(config("OUTPUT_DIR"))) / "simulations"
    output_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"Figure 2: 1 series of {n_bars:,} bars x "
        f"{len(FIGURE2_TRADES_PER_DAY)} frequencies "
        f"({FIGURE2_TRADES_PER_DAY[0]}-{FIGURE2_TRADES_PER_DAY[-1]} "
        f"trades/day) x {TICKS_PER_DAY} slots, S={FIGURE2_SPREAD * 100:.2f}%"
    )
    results = run_figure2(n_bars=n_bars, seed=args.seed)
    results.to_csv(output_dir / "figure2.csv", index=False)
    make_figure(results, output_dir / "figure2.pdf")
    print(f"Wrote figure2.csv and figure2.pdf to {output_dir}")


if __name__ == "__main__":
    main()
