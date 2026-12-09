"""Reproduce Table 2 of Ardia, Guidotti & Kroencke (2024, JFE 161, 103916).

The paper's Table 2 (p. 8) shows the mean and standard deviation of monthly
spread estimates from eight estimators, across two trading-frequency panels
(frequent: ``prob=1``; infrequent: ``prob=0.01``) and five spread values
(0.5, 1, 3, 5, 8 percent). This module runs the same Monte Carlo, writes a
tidy CSV, a LaTeX table in the paper's layout, and an integer difference
table (ours minus paper) so a reviewer can scan the discrepancies at a
glance.

The eight estimators are:

- ``EDGE``: our ``edge()``, wrapped by ``paper_spread`` to apply Eq. (26).
- ``OHL``, ``CHL``, ``OHLC``, ``CHLO``: the four DGE building blocks.
  ``edge_moments()`` returns a signed per-bar squared-spread series for each
  block (NaN at entry 0 and wherever a bar is undefined). The monthly
  estimate is ``sqrt(max(nanmean(series), 0))``, matching the paper's
  final-estimate convention (``sqrt(max(s2, 0))`` applied once at the end).
- ``AR``, ``CS``, ``Roll``: Part A's scalar estimators, already using the
  paper's conventions after PR #13 (CS is overnight-adjusted and wrapped
  by ``paper_spread``; Roll returns 0 for non-identifying bars).

Scale
-----
Default scale is ``TRIALS_DEFAULT`` (2,000 trials per cell). ``--full``
runs ``TRIALS_FULL`` (10,000, the paper's number). Both are defined in
``paper_values.py``.

``task_run_pytest`` depends on ``table2.csv`` so the test fixture in
``test_table2.py`` compares the published CSV — not a separate Monte
Carlo — against ``paper_values.py``. Published numbers = tested numbers.

Outputs (``OUTPUT_DIR / simulations/``)
---------------------------------------
- ``table2.csv``: tidy frame ``(panel, spread, estimator, mean, sd,
  n_valid, n_trials, seed)``. ``n_trials`` and ``seed`` let the test
  fixture reject a stale CSV built with mismatched settings.
- ``table2.tex``: LaTeX table in the paper's layout.
- ``table2_diffs.csv``: for each cell, our (mean, sd), the paper's
  (mean, sd), the mean difference in bps, and ``mean_diff_se`` =
  ``(ours - paper) / sqrt(ours_sd^2 / n_trials + paper_sd^2 / 10000)``
  so a reader can see how close each cell really is relative to the
  combined simulation error.
"""

# Shim so direct-script invocation (`python src/simulations/table2.py`)
# finds sibling top-level modules; the per-file ignore in ruff.toml covers
# the E402 this introduces on the imports below.
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

import argparse

import numpy as np
import pandas as pd

from estimators import (
    abdi_ranaldo,
    corwin_schultz,
    edge,
    edge_moments,
    paper_spread,
    roll,
)
from settings import config
from simulations.paper_values import (
    DAILY_VOLATILITY,
    DAYS_PER_MONTH,
    MEAN_ABS_TOL,
    MEAN_ABS_TOL_FAST,
    PANEL_A_PROB,
    PANEL_B_PROB,
    SD_REL_TOL,
    SD_REL_TOL_FAST,
    SPREADS,
    TABLE2_ESTIMATORS,
    TABLE2_PANEL_A,
    TABLE2_PANEL_B,
    TICKS_PER_DAY,
    TRIALS_DEFAULT,
    TRIALS_FULL,
)
DEFAULT_SEED = 2024
from simulations.simulator import simulate_ohlc


def _dge_spread(dge_per_bar: np.ndarray) -> float:
    """Collapse a per-bar DGE s2 series into a monthly spread.

    ``edge_moments().ohl`` (and ``chl`` / ``ohlc`` / ``chlo``) is a signed
    s2 series with NaN at entry 0 and where the per-bar moment is
    undefined. The monthly estimate takes the mean across bars and then
    the paper's ``sqrt(max(·, 0))``.
    """
    mean_s2 = float(np.nanmean(dge_per_bar))
    if np.isnan(mean_s2):
        return mean_s2
    return float(np.sqrt(max(mean_s2, 0.0)))


def monthly_estimates(df: pd.DataFrame) -> dict:
    """All eight Table 2 estimates on one month's OHLC frame."""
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
        "Roll": roll(o, h, low, c),
    }


def run_cell(
    *, prob: float, spread: float, n_trials: int, rng: np.random.Generator
) -> pd.DataFrame:
    """Run n_trials months of the (prob, spread) cell. Returns one row per trial."""
    rows = []
    for _ in range(n_trials):
        df = simulate_ohlc(
            n=DAYS_PER_MONTH,
            trades=TICKS_PER_DAY,
            prob=prob,
            spread=spread,
            volatility=DAILY_VOLATILITY,
            rng=rng,
        )
        rows.append(monthly_estimates(df))
    return pd.DataFrame(rows, columns=list(TABLE2_ESTIMATORS))


def summarise(trials: pd.DataFrame) -> pd.DataFrame:
    """Return a (Mean, Sd, N_valid) frame for one cell. Mean/Sd are in percent.

    ``N_valid`` is the count of non-NaN trials for each estimator. It should
    equal ``n_trials`` for every estimator if the pipeline is behaving; a
    smaller count means the estimator was undefined in some months (for
    example EDGE on a tiny Panel B sample where ``po`` or ``pc`` collapses).
    Jimmy flagged this on PR #19 so we record it per cell rather than
    silently dropping NaNs via ``pandas.DataFrame.mean``.
    """
    # ``ddof=1`` matches the usual unbiased sample standard deviation; the
    # paper does not specify but the difference at n=10,000 is negligible.
    summary = pd.DataFrame(
        {
            "Mean": trials.mean(axis=0) * 100,
            "Sd": trials.std(axis=0, ddof=1) * 100,
            "N_valid": trials.notna().sum(axis=0),
        }
    )
    return summary.reindex(TABLE2_ESTIMATORS)


def run_panel(
    *, prob: float, n_trials: int, rng: np.random.Generator
) -> pd.DataFrame:
    """Run all five spreads for a panel, returning a tidy
    ``(spread, estimator, mean, sd, n_valid)`` frame."""
    rows = []
    for s in SPREADS:
        summary = summarise(run_cell(prob=prob, spread=s, n_trials=n_trials, rng=rng))
        for est in TABLE2_ESTIMATORS:
            rows.append(
                dict(
                    spread=s,
                    estimator=est,
                    mean=float(summary.loc[est, "Mean"]),
                    sd=float(summary.loc[est, "Sd"]),
                    n_valid=int(summary.loc[est, "N_valid"]),
                )
            )
    return pd.DataFrame(rows)


def run_table2(*, n_trials: int, seed: int = 2024) -> pd.DataFrame:
    """Run both panels. Separate ``default_rng`` per panel for reproducibility.

    The returned frame carries ``n_trials`` and ``seed`` columns so a
    downstream reader (``test_table2.py``) can check it was built with the
    settings the tolerances are sized for.
    """
    rng_a = np.random.default_rng(seed)
    rng_b = np.random.default_rng(seed + 1)
    panel_a = run_panel(prob=PANEL_A_PROB, n_trials=n_trials, rng=rng_a)
    panel_b = run_panel(prob=PANEL_B_PROB, n_trials=n_trials, rng=rng_b)
    panel_a["panel"] = "A"
    panel_b["panel"] = "B"
    out = pd.concat([panel_a, panel_b], ignore_index=True)
    out["n_trials"] = n_trials
    out["seed"] = seed
    return out[
        ["panel", "spread", "estimator", "mean", "sd", "n_valid", "n_trials", "seed"]
    ]


def paper_dict_to_frame(panel: dict, label: str) -> pd.DataFrame:
    """Convert the paper_values dict into the same long format as run_table2."""
    rows = []
    for s, by_est in panel.items():
        for est, (m, sd) in by_est.items():
            rows.append(dict(panel=label, spread=s, estimator=est, mean=m, sd=sd))
    return pd.DataFrame(rows)


def diffs_in_bps(results: pd.DataFrame) -> pd.DataFrame:
    """Per-cell comparison vs the paper.

    Columns:

    - ``mean_diff_bps``: ``100 * (ours - paper)`` in basis points.
    - ``sd_diff_bps``:   ``100 * (sd_ours - sd_paper)``.
    - ``mean_diff_se``:  ``(ours - paper)`` divided by the combined
      standard error ``sqrt(sd_ours^2 / n_ours + sd_paper^2 / 10000)``.
      The paper reports Table 2 at 10,000 trials. A value of 2 means the
      difference is 2 combined standard errors — about the threshold
      where the gap stops being pure simulation noise.
    """
    paper = pd.concat(
        [
            paper_dict_to_frame(TABLE2_PANEL_A, "A"),
            paper_dict_to_frame(TABLE2_PANEL_B, "B"),
        ],
        ignore_index=True,
    )
    merged = results.merge(
        paper,
        on=["panel", "spread", "estimator"],
        suffixes=("_ours", "_paper"),
    )
    merged["mean_diff_bps"] = (merged.mean_ours - merged.mean_paper) * 100
    merged["sd_diff_bps"] = (merged.sd_ours - merged.sd_paper) * 100
    combined_se = np.sqrt(
        merged.sd_ours ** 2 / merged.n_valid + merged.sd_paper ** 2 / 10_000
    )
    merged["mean_diff_se"] = np.where(
        combined_se > 0, (merged.mean_ours - merged.mean_paper) / combined_se, np.nan
    )
    return merged[
        [
            "panel",
            "spread",
            "estimator",
            "mean_ours",
            "mean_paper",
            "mean_diff_bps",
            "mean_diff_se",
            "sd_ours",
            "sd_paper",
            "sd_diff_bps",
            "n_valid",
        ]
    ]


def format_latex(
    results: pd.DataFrame,
    n_trials: int,
    diffs: pd.DataFrame,
    mean_abs_tol: float,
    sd_rel_tol: float,
) -> str:
    """LaTeX table in the paper's two-panel layout.

    The caption's qualitative claims are drawn from Table 2 itself:
    EDGE tracks the true spread closely across both panels; CS is
    severely downward biased under infrequent trading; finite-sample
    bias remains at the smallest spread, and the caption states from
    the data on which side of S each quoted estimate falls. The earlier
    "every estimator biased up at S=0.5%" claim was wrong (Weijie's
    PR #19 review): zero-truncation adds upward pressure but does not
    always dominate finite-sample noise.

    Every numeric claim in the caption — the pass counts, and the
    illustrative S=0.5% values for EDGE / Roll / CS — is formatted from
    ``results`` at runtime so a rerun with different numbers keeps the
    caption true (per rubric: "every statistic in the LaTeX document
    is generated automatically by the code", and Jimmy's PR #19
    round-3 note that the earlier hardcoded 0.44 / 1.44 were the paper's
    numbers, not ours).
    """
    n_cells = len(diffs)
    n_mean_within = int((diffs["mean_diff_bps"].abs() <= mean_abs_tol * 1e4).sum())
    sd_rel = (diffs["sd_ours"] - diffs["sd_paper"]).abs() / diffs["sd_paper"]
    n_sd_within = int((sd_rel <= sd_rel_tol).sum())
    pass_str = (
        f"All {n_cells} mean and {n_cells} sd checks pass the pre-registered "
        f"tolerance ({int(mean_abs_tol * 1e4)} bps absolute for the mean, "
        f"{int(sd_rel_tol * 100)}\\% relative for the sd)"
        if (n_mean_within == n_cells and n_sd_within == n_cells)
        else (
            f"{n_mean_within} of {n_cells} mean checks and {n_sd_within} of "
            f"{n_cells} sd checks within the pre-registered tolerance"
        )
    )

    # Illustrative S=0.5% numbers for the caption, generated from ``results``.
    def _mean(panel: str, spread: float, estimator: str) -> float:
        row = results[
            (results.panel == panel)
            & (results.spread == spread)
            & (results.estimator == estimator)
        ]
        return float(row.iloc[0]["mean"])

    edge_a_half = _mean("A", 0.005, "EDGE")
    roll_a_half = _mean("A", 0.005, "Roll")
    cs_b_half = _mean("B", 0.005, "CS")

    def _side(mean_pct: float, true_pct: float = 0.5) -> str:
        """Which side of the true S=0.5% a caption value falls on, at 2 dp."""
        shown = round(mean_pct, 2)
        return "below" if shown < true_pct else "above" if shown > true_pct else "at"

    lines = [
        r"\begin{table}",
        r"\centering",
        r"\caption{Reproduction of Ardia, Guidotti \& Kroencke (2024), Table 2. "
        r"Monthly estimates from simulated daily prices. Panel A frequent "
        r"trading (prob = 1, one trade per minute slot); Panel B infrequent "
        r"trading (prob = 0.01, about 3.9 observed trades per day). "
        f"Means and standard deviations in percent, across {n_trials:,} "
        r"simulated months of 21 daily bars $\times$ 390 minute slots, "
        r"daily volatility 3\%. EDGE tracks the true spread $S$ closely in "
        r"both panels. CS is severely downward biased under infrequent "
        r"trading, and finite-sample bias remains at $S=0.5\%$ "
        f"(EDGE averages {edge_a_half:.2f}\\% in Panel A, {_side(edge_a_half)} "
        f"the true 0.50\\%, and Roll {roll_a_half:.2f}\\%, "
        f"{_side(roll_a_half)} it; CS reports {cs_b_half:.2f}\\% in "
        f"Panel B). {pass_str}.}}",
        r"\label{tab:table2_reproduction}",
        r"\begin{tabular}{l l " + " ".join(["r"] * len(TABLE2_ESTIMATORS)) + "}",
        r"\toprule",
        " & & " + " & ".join(TABLE2_ESTIMATORS) + r" \\",
        r"\midrule",
    ]
    for panel_label, panel_name in [("A", "Frequent"), ("B", "Infrequent")]:
        lines.append(rf"\multicolumn{{{len(TABLE2_ESTIMATORS) + 2}}}{{l}}"
                     rf"{{Panel {panel_label}: {panel_name} trading}} \\")
        for s in SPREADS:
            cell = results[(results.panel == panel_label) & (results.spread == s)]
            row_means = " & ".join(
                f"{cell[cell.estimator == e].iloc[0]['mean']:.2f}"
                for e in TABLE2_ESTIMATORS
            )
            row_sds = " & ".join(
                f"({cell[cell.estimator == e].iloc[0]['sd']:.2f})"
                for e in TABLE2_ESTIMATORS
            )
            lines.append(rf"$S={s * 100:.2f}\%$ & Mean & {row_means} \\")
            lines.append(rf" & (sd) & {row_sds} \\")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full",
        action="store_true",
        help=(
            "Run with the paper's trial count "
            f"({TRIALS_FULL:,}). Default is {TRIALS_DEFAULT:,}."
        ),
    )
    parser.add_argument(
        "--seed", type=int, default=DEFAULT_SEED, help="Base seed"
    )
    args = parser.parse_args()
    n_trials = TRIALS_FULL if args.full else TRIALS_DEFAULT

    output_dir = Path(str(config("OUTPUT_DIR"))) / "simulations"
    output_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"Reproducing Table 2 with {n_trials:,} trials per cell "
        f"(10 cells, 8 estimators)."
    )
    results = run_table2(n_trials=n_trials, seed=args.seed)
    results.to_csv(output_dir / "table2.csv", index=False)
    diffs = diffs_in_bps(results)
    diffs.to_csv(output_dir / "table2_diffs.csv", index=False)
    # Caption's "within tolerance" line is generated from diffs, so the
    # claim stays true across reruns. --full uses the stricter (10 bps,
    # 25%) pair; the default 2,000-trial run uses the _FAST pair.
    if args.full:
        mean_tol, sd_tol = MEAN_ABS_TOL, SD_REL_TOL
    else:
        mean_tol, sd_tol = MEAN_ABS_TOL_FAST, SD_REL_TOL_FAST
    (output_dir / "table2.tex").write_text(
        format_latex(results, n_trials, diffs, mean_tol, sd_tol)
    )

    biggest = diffs.reindex(diffs.mean_diff_bps.abs().sort_values(ascending=False).index)
    print(f"\nWrote table2.csv, table2.tex, table2_diffs.csv to {output_dir}")
    print("\nLargest mean discrepancies (ours - paper, bps):")
    print(biggest.head(10)[
        ["panel", "spread", "estimator", "mean_ours", "mean_paper", "mean_diff_bps"]
    ].to_string(index=False))


if __name__ == "__main__":
    main()
