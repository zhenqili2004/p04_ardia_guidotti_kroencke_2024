"""
Priority-1 Monte Carlo experiments for the extension: EDGE under order
splitting, and the OHLC-only estimator rho_hat.

Each experiment is a grid of cells (one simulation design per cell); each
cell is simulated `n_trials` times with `simulations.simulate_ohlc_violations`,
and every trial is scored by all estimators. Results go to
`_output/extension/`:

    <stem>_trials.parquet   one row per trial: design, ground truth,
                            EDGE diagnostics, and every estimator's estimate
    <stem>.parquet          long summary, one row per cell x estimator

Experiments
-----------
e1   Order splitting (main P1 result). rho in {0, 0.1, ..., 0.8} x trades
     per bar in {2, 5, 10, 20, 50, 100, 390}, with prob = 1, so only the
     number of trades per bar changes.
e1b  Thinning by minutes without trades, reported separately from e1:
     prob in {0.05, 0.1, 0.25, 0.5} with 390 time slots per bar, for
     rho = 0 and for rho = 0.5 under both sign-persistence models. Under
     `persistence="time"` the boundary correlation rho_b falls with prob;
     under "trade" it stays rho.
e6   Precision of rho_hat. Sample size n_bars in {250, 1000, 2000, 10000}
     x spread / per-bar volatility in {0.1, 0.33, 0.67, 2}, rho = 0.3.
e1p  The paper's simulation design (descriptive only): one month of 21
     daily bars, daily volatility 3%, S = 1% (S / volatility = 0.33) and
     S = 3% (S / volatility = 1), with the same rho x trades grid as e1
     (prob = 1). Its rho = 0, 390-trade rows are a consistency check with
     the paper's Table 2, Panel A (S = 1%: EDGE 0.90%, CS 1.03%; S = 3%:
     EDGE 2.88%, CS 2.93%), not a replication: replicating Table 2 is the
     replication task's (Task A2). The S = 3% rows show how the splitting
     bias moves with EDGE's weight w2. rho_hat's median and sd are reported
     too, to show that one month of daily bars cannot estimate rho (for the
     reliability map). e1p gets no pass / fail verdict.

Base design (e1, e1b, e6): spread S = 1%, 390 time slots per bar, every
slot trades, 2,000 bars, S / volatility = 0.67, no overnight return, no
impact, auctions or tick. Volatility is set from the spread-to-volatility
ratio, so the ratio stored with each cell is exact (e1p instead sets the
volatility, 3%, and stores the ratio it implies).

Why e1 departs from Task A2's design. Task A2's Monte Carlo uses S = 1% and
a per-bar volatility of 3% (S / volatility = 0.33). e1 keeps S = 1% and
lowers the per-bar volatility to 1% / 0.67 = 1.49%, so S / volatility =
0.67, for two reasons: at 0.33 with 2,000 bars the sd of rho_hat is about
0.27 by the prototype's rule sd ~ 1.3 / sqrt(N) * (volatility / S)^2 (e6
measures it; the report quotes the value), too large to show how rho_hat tracks rho_b; and the pre-registered
applicable region for rho_hat (`criteria.APPLICABLE_REGION`) requires
S / volatility >= 0.67, so at 0.33 no e1 cell would be scored. The record
in git: the region's bound of 0.67 was committed in 1415da9 (`criteria.py`,
PR #1), before this file existed, and e1's ratio of 0.67 is already in this
file's first commit, e5e3b1f, and has not changed since (`git log -S "0.67"
-- src/extension/criteria.py src/extension/experiments.py`). e6 and e1p
cover S / volatility = 0.33.

Estimators and conventions
--------------------------
EDGE, its four DGE building blocks (OHL, OHLC, CHL, CHLO, from
`edge_moments`), AR, CS, Roll and the rho-robust `spread_x1`, following the
paper's conventions:

- a squared-spread estimate below zero is reset to zero only at the final
  estimate (Eq. 26, Section 3.2; the paper's simulations in Table 2 do the
  same): EDGE = sqrt(max(S_hat^2, 0)), and likewise for each DGE (the mean
  of its per-bar terms), spread_x1 and AR. Means across trials are taken
  after that reset, as in Table 2, which reports means and standard
  deviations;
- CS includes the overnight adjustment, and its two-day estimates are
  averaged before the reset, not clipped window by window;
- Roll is 0 when the serial covariance is non-negative;
- the fraction of non-positive estimates (FNPE) is counted before the
  reset. The paper reports the FNPE for its empirical estimates (Table 3);
  Table 2 does not report it.

rho_hat, its standard error and its interval come from
`extension.edge_diagnostics`, at the level in
`extension.criteria.RHO_HAT_CI_LEVEL`.

Ground truth
------------
Measured on each simulated path (see `simulations.violations`):
`effective_spread` (all trades), `effective_spread_open_close` (open and
close trades only, what EDGE targets) and `rho_b_realized` (the truth for
rho_hat, `extension.criteria.RHO_HAT_TRUTH`). Spread errors are reported
against both spread truths. Strictly, OHL and OHLC target the open spread
and CHL and CHLO the close spread (the paper's Table 1); in these
experiments every trade pays the same spread, so both equal the open/close
truth. Designs with auctions or a tick (Priority 2) will need the open and
close truths separately.

Seeds and reproducibility
-------------------------
Trial `i` of cell `c` in experiment `e` draws from
`np.random.SeedSequence([EXTENSION_BASE_SEED, EXPERIMENT_SEED_IDS[e], c, i])`.
A result therefore does not depend on the order trials run in, how they
are split into chunks, or how many worker processes run them. Outputs hold
no timestamps, host names or paths, so two runs of the same commit give
equal DataFrames.

Run
---
    python src/extension/experiments.py e1           # default scale
    python src/extension/experiments.py e1 --full    # more trials, slower

The default scale (400 trials per cell) is what `doit` runs and what the
report cites; `--full` (1,000 trials) is for checking that conclusions do
not change. `--workers` sets the number of processes (default: the number
of CPUs, at most 8); it changes run time, never results.
"""

# Shim so direct-script invocation (`python src/extension/experiments.py`)
# finds sibling top-level packages (estimators, settings, simulations, ...).
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

import argparse
import os
import warnings
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np
import pandas as pd

from estimators import abdi_ranaldo, corwin_schultz, edge_moments, roll
from extension import criteria
from extension.diagnostics import edge_diagnostics
from extension.predictions import applicable_prediction, predicted_s2
from settings import config
from simulations import simulate_ohlc_violations

# ---------------------------------------------------------------------------
# Committed constants (never read from .env).
# ---------------------------------------------------------------------------
EXTENSION_BASE_SEED = 20261120  # date the instructor approved the extension

# Seed ids are fixed per experiment; 2-5 are reserved for the P2 experiments.
EXPERIMENT_SEED_IDS = {"e1": 1, "e1b": 10, "e6": 6, "e1p": 11}

N_TRIALS = {"default": 400, "full": 1000}

DEFAULT_MAX_WORKERS = 8  # each worker holds one path; memory grows with bars x trades
TRIALS_PER_CHUNK = 20

BASE_DESIGN = {
    "n_bars": 2000,
    "trades": 390,
    "prob": 1.0,
    "spread": 0.01,
    "spread_to_volatility": 0.67,
    "overnight": 0.0,
    "rho": 0.0,
    "persistence": "time",
    "alpha": 0.0,
    "impact": "surprise",
    "auction_open": False,
    "auction_close": False,
    "tick": np.nan,  # NaN = no tick grid (parquet has no None for floats)
}

# Columns that describe a cell, in output order.
DESIGN_COLUMNS = [
    "experiment",
    "cell",
    "n_bars",
    "trades",
    "prob",
    "trades_per_bar_expected",
    "spread",
    "spread_to_volatility",
    "volatility",
    "overnight",
    "rho",
    "persistence",
    "alpha",
    "impact",
    "auction_open",
    "auction_close",
    "tick",
    "prediction",
]

TRUTH_COLUMNS = [
    "rho_b_realized",
    "rho_b_expected",
    "boundary_gap_mean",
    "effective_spread",
    "effective_spread_open_close",
    "trades_per_bar",
]

DIAGNOSTIC_COLUMNS = [
    "s2",
    "w2",
    "predicted_s2",
    "rho_hat",
    "rho_hat_se",
    "rho_hat_ci_low",
    "rho_hat_ci_high",
    "z_overid",
    "reliable",
]

SPREAD_ESTIMATORS = [
    "EDGE",
    "OHL",
    "OHLC",
    "CHL",
    "CHLO",
    "AR",
    "CS",
    "Roll",
    "spread_x1",
]


# ---------------------------------------------------------------------------
# Experiment grids.
# ---------------------------------------------------------------------------
def _grid_e1() -> list[dict]:
    rhos = [round(0.1 * k, 1) for k in range(9)]  # 0.0, 0.1, ..., 0.8
    trades = [2, 5, 10, 20, 50, 100, 390]
    return [{"rho": r, "trades": t} for r in rhos for t in trades]


def _grid_e1b() -> list[dict]:
    rows = []
    for prob in [0.05, 0.1, 0.25, 0.5]:
        # With rho = 0 the two persistence models give identical paths.
        rows.append({"prob": prob, "rho": 0.0})
        for persistence in ["time", "trade"]:
            rows.append({"prob": prob, "rho": 0.5, "persistence": persistence})
    return rows


def _grid_e1p() -> list[dict]:
    # The paper's Table 2 design: 21 daily bars, daily volatility 3%.
    rhos = [round(0.1 * k, 1) for k in range(9)]
    trades = [2, 5, 10, 20, 50, 100, 390]
    return [
        {"n_bars": 21, "volatility": 0.03, "spread": s, "rho": r, "trades": t}
        for s in [0.01, 0.03]
        for r in rhos
        for t in trades
    ]


def _grid_e6() -> list[dict]:
    n_bars = [250, 1000, 2000, 10000]
    ratios = [0.1, 0.33, 0.67, 2.0]
    return [
        {"n_bars": n, "spread_to_volatility": q, "rho": 0.3}
        for n in n_bars
        for q in ratios
    ]


@dataclass(frozen=True)
class Experiment:
    """
    One experiment: its output file stem, its grid of designs, and whether
    `extension.verdicts` scores it against the pre-registered criteria
    (False for descriptive experiments).
    """

    stem: str
    grid: Callable[[], list[dict]]
    description: str
    scored: bool = True


EXPERIMENTS = {
    "e1": Experiment(
        "e1_order_splitting",
        _grid_e1,
        "Order splitting: rho x trades per bar (prob = 1)",
    ),
    "e1b": Experiment(
        "e1b_prob_thinning",
        _grid_e1b,
        "Minutes without trades: prob x persistence (390 slots per bar)",
    ),
    "e6": Experiment(
        "e6_precision",
        _grid_e6,
        "Precision of rho_hat: n_bars x spread / volatility (rho = 0.3)",
    ),
    "e1p": Experiment(
        "e1p_paper_design",
        _grid_e1p,
        "Paper's design (21 daily bars, volatility 3%): S x rho x trades",
        scored=False,
    ),
}

# Experiments scored by `extension.verdicts`.
SCORED_EXPERIMENTS = [name for name, e in EXPERIMENTS.items() if e.scored]


def experiment_cells(experiment: str) -> list[dict]:
    """
    The designs of an experiment, one dict per cell, in grid order.

    Each cell is BASE_DESIGN updated with the grid row, plus the experiment
    name, the cell index, the volatility implied by the spread-to-volatility
    ratio (or, if the row sets the volatility, the ratio it implies), the
    expected trades per bar and the prediction that applies.
    """
    cells = []
    for index, overrides in enumerate(EXPERIMENTS[experiment].grid()):
        design = {**BASE_DESIGN, **overrides}
        if "volatility" in overrides:
            design["spread_to_volatility"] = design["spread"] / design["volatility"]
        else:
            design["volatility"] = design["spread"] / design["spread_to_volatility"]
        design["trades_per_bar_expected"] = design["trades"] * design["prob"]
        design["prediction"] = applicable_prediction(
            rho=design["rho"],
            alpha=design["alpha"],
            auction_open=design["auction_open"],
            auction_close=design["auction_close"],
            has_tick=not np.isnan(design["tick"]),
        )
        design["experiment"] = experiment
        design["cell"] = index
        cells.append({col: design[col] for col in DESIGN_COLUMNS})
    return cells


# ---------------------------------------------------------------------------
# Estimators, with the paper's conventions.
# ---------------------------------------------------------------------------
def _from_squared(s2: float) -> tuple[float, bool]:
    """(sqrt(max(s2, 0)), s2 <= 0), keeping NaN as NaN (not non-positive)."""
    if not np.isfinite(s2):
        return np.nan, False
    return float(np.sqrt(max(s2, 0.0))), bool(s2 <= 0)


def estimate_spreads(open, high, low, close) -> tuple[dict, object]:
    """
    Every spread estimator on one sample, with the paper's conventions.

    Returns
    -------
    estimates : dict
        {name: (estimate, non_positive)} for each name in SPREAD_ESTIMATORS.
        `non_positive` says whether the estimate was <= 0 before the final
        reset to zero (Roll: whether the serial covariance was >= 0).
    diagnostics : extension.EdgeDiagnostics
        The EDGE diagnostics of the same sample.
    """
    o, h, low_, c = (np.asarray(x, dtype=float) for x in (open, high, low, close))
    diag = edge_diagnostics(o, h, low_, c, level=criteria.RHO_HAT_CI_LEVEL)
    moments = edge_moments(o, h, low_, c)

    out = {"EDGE": _from_squared(diag.s2)}
    for name, terms in (
        ("OHL", moments.ohl),
        ("OHLC", moments.ohlc),
        ("CHL", moments.chl),
        ("CHLO", moments.chlo),
    ):
        finite = terms[np.isfinite(terms)]
        out[name] = _from_squared(float(finite.mean()) if finite.size else np.nan)

    ar = abdi_ranaldo(o, h, low_, c)  # already sqrt(max(0, mean)), Eq. 26 style
    out["AR"] = (ar, bool(ar == 0)) if np.isfinite(ar) else (np.nan, False)

    cs = corwin_schultz(o, h, low_, c, overnight_adjust=True, clip_negative=False)
    out["CS"] = (max(cs, 0.0), bool(cs <= 0)) if np.isfinite(cs) else (np.nan, False)

    # A serial covariance >= 0 is reported by roll() as NaN before #13 and as
    # 0.0 after it. Both are the paper's "reset to zero", so both set the flag.
    r = roll(o, h, low_, c)
    if np.isfinite(r):
        out["Roll"] = (r, bool(r == 0))
    elif c.size >= 3 and np.isfinite(np.log(c)).all():
        out["Roll"] = (0.0, True)
    else:
        out["Roll"] = (np.nan, False)

    sx1 = diag.spread_x1  # sqrt(max(mean(x1), 0))
    out["spread_x1"] = (sx1, bool(sx1 == 0)) if np.isfinite(sx1) else (np.nan, False)
    return out, diag


# ---------------------------------------------------------------------------
# Running trials.
# ---------------------------------------------------------------------------
def trial_rng(experiment: str, cell: int, trial: int) -> np.random.Generator:
    """The generator for one trial (see "Seeds" in the module docstring)."""
    seq = np.random.SeedSequence(
        [EXTENSION_BASE_SEED, EXPERIMENT_SEED_IDS[experiment], cell, trial]
    )
    return np.random.default_rng(seq)


def run_trial(design: dict, trial: int) -> dict:
    """Simulate one trial of a cell and score it. Returns one flat record."""
    tick = design["tick"]
    bars, truth = simulate_ohlc_violations(
        n=int(design["n_bars"]),
        trades=int(design["trades"]),
        prob=design["prob"],
        spread=design["spread"],
        volatility=design["volatility"],
        overnight=design["overnight"],
        rho=design["rho"],
        persistence=design["persistence"],
        alpha=design["alpha"],
        impact=design["impact"],
        auction_open=design["auction_open"],
        auction_close=design["auction_close"],
        tick=None if np.isnan(tick) else tick,
        return_truth=True,
        rng=trial_rng(design["experiment"], design["cell"], trial),
    )
    with warnings.catch_warnings():
        # rho_hat warns when mean(x1) <= 0 (small samples with S / sigma
        # small); the trial records the NaN, which the summary counts.
        warnings.simplefilter("ignore", RuntimeWarning)
        estimates, diag = estimate_spreads(bars.Open, bars.High, bars.Low, bars.Close)

    record = {**design, "trial": trial}
    record.update({key: truth[key] for key in TRUTH_COLUMNS})
    record.update(
        s2=diag.s2,
        w2=diag.w2,
        predicted_s2=predicted_s2(
            design["prediction"],
            spread=design["spread"],
            alpha=design["alpha"],
            w2=diag.w2,
            rho_b=truth["rho_b_realized"],
        ),
        rho_hat=diag.rho_hat,
        rho_hat_se=diag.rho_hat_se,
        rho_hat_ci_low=diag.rho_hat_ci[0],
        rho_hat_ci_high=diag.rho_hat_ci[1],
        z_overid=diag.z_overid,
        reliable=diag.reliable,
    )
    for name in SPREAD_ESTIMATORS:
        value, non_positive = estimates[name]
        record[name] = value
        record[f"{name}_nonpositive"] = non_positive
    return record


def _run_chunk(job: tuple[dict, int, int]) -> list[dict]:
    """Run trials [start, stop) of one cell (the unit of parallel work)."""
    design, start, stop = job
    return [run_trial(design, trial) for trial in range(start, stop)]


def trial_columns() -> list[str]:
    """Column order of the per-trial table."""
    estimator_cols = []
    for name in SPREAD_ESTIMATORS:
        estimator_cols += [name, f"{name}_nonpositive"]
    return (
        DESIGN_COLUMNS + ["trial"] + TRUTH_COLUMNS + DIAGNOSTIC_COLUMNS + estimator_cols
    )


def run_trials(
    cells: list[dict],
    n_trials: int,
    workers: int = 1,
    chunk: int = TRIALS_PER_CHUNK,
) -> pd.DataFrame:
    """
    Run `n_trials` trials of every cell; one row per trial, sorted by cell
    and trial. `workers` > 1 runs chunks in separate processes; the result
    is identical for any `workers` and `chunk`.
    """
    jobs = [
        (design, start, min(start + chunk, n_trials))
        for design in cells
        for start in range(0, n_trials, chunk)
    ]
    if workers > 1 and len(jobs) > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            chunks = list(pool.map(_run_chunk, jobs))
    else:
        chunks = [_run_chunk(job) for job in jobs]
    rows = [row for part in chunks for row in part]
    trials = pd.DataFrame(rows, columns=trial_columns())
    return trials.sort_values(["cell", "trial"], kind="stable").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Summaries.
# ---------------------------------------------------------------------------
SUMMARY_COLUMNS = (
    DESIGN_COLUMNS
    + ["n_trials"]
    + [f"{key}_mean" for key in TRUTH_COLUMNS]
    + [
        "estimator",
        "n_valid",
        "mean",
        "median",
        "bias_open_close",
        "rmse_open_close",
        "bias_all",
        "rmse_all",
        "fnpe",
        "mean_s2",
        "se_s2",
        "mean_predicted_s2",
        "mean_w2",
        "median_bias",
        "sd",
        "coverage",
        "reject_rate",
        "reliable_rate",
        "mean_se",
        "coverage_expected",
    ]
)


def _spread_row(g: pd.DataFrame, name: str) -> dict:
    est = g[name].to_numpy(dtype=float)
    valid = np.isfinite(est)
    row = {"estimator": name, "n_valid": int(valid.sum())}
    if not valid.any():
        return row
    e = est[valid]
    err_oc = e - g["effective_spread_open_close"].to_numpy(dtype=float)[valid]
    err_all = e - g["effective_spread"].to_numpy(dtype=float)[valid]
    row.update(
        mean=float(e.mean()),
        median=float(np.median(e)),
        sd=float(e.std(ddof=1)) if e.size > 1 else np.nan,
        bias_open_close=float(err_oc.mean()),
        rmse_open_close=float(np.sqrt(np.mean(err_oc**2))),
        bias_all=float(err_all.mean()),
        rmse_all=float(np.sqrt(np.mean(err_all**2))),
        fnpe=float(g[f"{name}_nonpositive"].to_numpy(dtype=bool)[valid].mean()),
    )
    if name == "EDGE":
        s2 = g["s2"].to_numpy(dtype=float)[valid]
        row.update(
            mean_s2=float(s2.mean()),
            se_s2=float(s2.std(ddof=1) / np.sqrt(s2.size)) if s2.size > 1 else np.nan,
            mean_predicted_s2=float(
                np.mean(g["predicted_s2"].to_numpy(dtype=float)[valid])
            ),
            mean_w2=float(np.mean(g["w2"].to_numpy(dtype=float)[valid])),
        )
    return row


def _rho_hat_row(g: pd.DataFrame) -> dict:
    """
    rho_hat against its truth (criteria.RHO_HAT_TRUTH) in one cell.

    A trial whose rho_hat is undefined (NaN) counts as not covering the
    truth; median bias and sd use the defined trials. The z-test of
    E[x1] = E[x2] is defined whether or not rho_hat is, so every trial with
    a finite z counts toward the rejection rate.

    Two supplementary columns, not used by the verdicts: `mean_se`, the mean
    of the standard errors (to compare with `sd`), and `coverage_expected`,
    coverage of `rho_b_expected`, the boundary correlation the design
    implies. The realised rho_b of a path moves together with rho_hat, most
    when the bounce dominates (spread large relative to volatility), so
    coverage of the realised value can exceed the interval's level even when
    the standard error is right. These two columns were added after the
    first runs showed that (see the PR description).
    """
    truth = g[criteria.RHO_HAT_TRUTH].to_numpy(dtype=float)
    rho = g["rho_hat"].to_numpy(dtype=float)
    lo = g["rho_hat_ci_low"].to_numpy(dtype=float)
    hi = g["rho_hat_ci_high"].to_numpy(dtype=float)
    z = g["z_overid"].to_numpy(dtype=float)
    valid = np.isfinite(rho) & np.isfinite(truth)
    z_crit = NormalDist().inv_cdf(0.5 + criteria.RHO_HAT_CI_LEVEL / 2.0)
    expected = g["rho_b_expected"].to_numpy(dtype=float)
    with np.errstate(invalid="ignore"):
        covered = (lo <= truth) & (truth <= hi)
        covered_expected = (lo <= expected) & (expected <= hi)
        rejected = np.abs(z) > z_crit
    row = {
        "estimator": "rho_hat",
        "n_valid": int(valid.sum()),
        "coverage": float(np.mean(covered)),
        "reject_rate": float(np.mean(rejected)),
        "reliable_rate": float(np.mean(g["reliable"].to_numpy(dtype=bool))),
        "coverage_expected": float(np.mean(covered_expected)),
    }
    if valid.any():
        err = rho[valid] - truth[valid]
        row.update(
            mean=float(rho[valid].mean()),
            median=float(np.median(rho[valid])),
            median_bias=float(np.median(err)),
            sd=float(rho[valid].std(ddof=1)) if valid.sum() > 1 else np.nan,
            mean_se=float(np.nanmean(g["rho_hat_se"].to_numpy(dtype=float)[valid])),
        )
    return row


def summarize(trials: pd.DataFrame) -> pd.DataFrame:
    """
    Long summary of a per-trial table: one row per cell x estimator.

    Means and medians are over the defined estimates, after the reset of
    negative estimates to zero. Spread estimators get mean, median, sd
    across trials (the paper's Table 2 reports means and sds), bias and
    RMSE against both truths (per trial, then averaged), FNPE (counted
    before the reset) and the number of defined estimates; the EDGE row
    also carries the mean of S_hat^2, its standard error and the mean
    predicted S^2. The `rho_hat` row carries its mean, median, median bias,
    sd, interval coverage, the z-test rejection rate, the share of trials
    flagged reliable, and the supplementary `mean_se` and
    `coverage_expected` (see `_rho_hat_row`).
    """
    rows = []
    for _, g in trials.groupby("cell", sort=True):
        base = {col: g[col].iloc[0] for col in DESIGN_COLUMNS}
        base["n_trials"] = len(g)
        for key in TRUTH_COLUMNS:
            base[f"{key}_mean"] = float(g[key].mean())
        for name in SPREAD_ESTIMATORS:
            rows.append({**base, **_spread_row(g, name)})
        rows.append({**base, **_rho_hat_row(g)})
    summary = pd.DataFrame(rows, columns=SUMMARY_COLUMNS)
    float_cols = [c for c in SUMMARY_COLUMNS[SUMMARY_COLUMNS.index("mean") :]]
    summary[float_cols] = summary[float_cols].astype(float)
    return summary


# ---------------------------------------------------------------------------
# Entry point.
# ---------------------------------------------------------------------------
def output_paths(experiment: str, output_dir: Path) -> tuple[Path, Path]:
    """(summary parquet, per-trial parquet) of an experiment."""
    stem = EXPERIMENTS[experiment].stem
    return output_dir / f"{stem}.parquet", output_dir / f"{stem}_trials.parquet"


def run_experiment(
    experiment: str, scale: str = "default", workers: int = 1
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run one experiment at a scale. Returns (summary, trials)."""
    trials = run_trials(experiment_cells(experiment), N_TRIALS[scale], workers=workers)
    return summarize(trials), trials


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Run one extension experiment and write its parquet files."
    )
    parser.add_argument("experiment", choices=sorted(EXPERIMENTS))
    parser.add_argument(
        "--full",
        action="store_true",
        help=f"{N_TRIALS['full']} trials per cell instead of {N_TRIALS['default']}.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=min(DEFAULT_MAX_WORKERS, os.cpu_count() or 1),
        help="Worker processes (changes run time, never results).",
    )
    args = parser.parse_args(argv)
    scale = "full" if args.full else "default"

    output_dir = Path(str(config("OUTPUT_DIR"))) / "extension"
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path, trials_path = output_paths(args.experiment, output_dir)

    cells = experiment_cells(args.experiment)
    print(
        f"{args.experiment}: {EXPERIMENTS[args.experiment].description}; "
        f"{len(cells)} cells x {N_TRIALS[scale]} trials, {args.workers} workers"
    )
    summary, trials = run_experiment(args.experiment, scale, workers=args.workers)
    trials.to_parquet(trials_path, index=False)
    summary.to_parquet(summary_path, index=False)
    print(f"Wrote {summary_path.name} and {trials_path.name} to {output_dir}")


if __name__ == "__main__":
    # Run through the package module so worker processes unpickle
    # `extension.experiments._run_chunk`, not a `__main__` copy.
    from extension.experiments import main as _main

    _main()
