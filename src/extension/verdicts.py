"""
Score the extension's results against the pre-registered criteria.

Reads the experiment summaries written by `extension.experiments` and the
thresholds in `extension.criteria`, and writes
`_output/extension/criteria_verdicts.parquet`: one row per criterion and
cell it applies to, with the statistic, its bounds and whether it passed.

A row that did not pass is a result, not an error: this script never fails
because a criterion is not met, and the thresholds are read from
`criteria.py`, never restated or loosened here.

Criteria scored (README, "How we will know it worked")
------------------------------------------------------
edge_vs_bidask (P1)
    max |estimators.edge - bidask.edge| over the author's reference data
    (`estimators/_fixtures/`: the full file, the file with missing values,
    and the first 10 rows of the full file, where the squared-spread
    estimate is negative),
    with `sign=False` and `sign=True`; at most `EDGE_VS_BIDASK_ABS_TOL`.
prediction_<key> (P1 for order splitting, P2 otherwise)
    In every cell where a prediction applies (see
    `extension.predictions.applicable_prediction`) and that meets
    `PREDICTION_CHECK_REGION`: |mean S_hat^2 / mean predicted S^2 - 1|, at
    most `PREDICTION_MAX_REL_ERROR_S2`. The price-impact and opening-auction
    predictions apply to no cell of e1, e1b or e6 (alpha = 0, no auctions),
    so they get rows only once the Priority 2 experiments are run.
rho_hat_median_bias, rho_hat_coverage (P1)
    In every cell of `APPLICABLE_REGION`: |median(rho_hat - truth)| at most
    `RHO_HAT_MAX_ABS_MEDIAN_BIAS`, and interval coverage inside
    `RHO_HAT_COVERAGE_RANGE`, against `RHO_HAT_TRUTH`.

Each criterion is scored in every cell it applies to, in every scored
experiment (e1, e1b, e6), so no cell is picked after the fact. The
paper-design experiment e1p is descriptive and gets no verdict (its 21-bar
samples are outside both regions anyway). The `se` column is an approximate
standard error of the statistic, to tell a near miss from a clear failure.
Cells of the failure regions get no row: they are reported as results in
the experiment summaries, without a threshold.

Run `python src/extension/verdicts.py` after the experiments.
"""

# Shim so direct-script invocation finds sibling top-level packages.
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

import numpy as np
import pandas as pd

from extension import criteria
from extension.experiments import SCORED_EXPERIMENTS, output_paths
from settings import config

FIXTURES_DIR = Path(_SRC) / "estimators" / "_fixtures"
VERDICTS_FILE = "criteria_verdicts.parquet"

# Design columns copied into each verdict row, so the table reads alone.
VERDICT_DESIGN_COLUMNS = [
    "n_bars",
    "trades",
    "prob",
    "trades_per_bar_expected",
    "spread_to_volatility",
    "rho",
    "persistence",
]

VERDICT_COLUMNS = (
    ["criterion", "priority", "experiment", "cell"]
    + VERDICT_DESIGN_COLUMNS
    + [
        "statistic",
        "value",
        "threshold_low",
        "threshold_high",
        "se",
        "n_trials",
        "passed",
    ]
)

# What each criterion's value is, for readers of the table.
STATISTICS = {
    "edge_vs_bidask": "max |edge - bidask.edge| on the reference data",
    "prediction": "|mean S_hat^2 / mean predicted S^2 - 1|",
    "rho_hat_median_bias": "|median(rho_hat - rho_b_realized)|",
    "rho_hat_coverage": "share of trials whose interval covers rho_b_realized",
}


def in_region(row: pd.Series, region: dict) -> bool:
    """
    Whether a summary row's design meets every condition of a region dict.

    Keys follow `criteria.py`: `min_*` keys are lower bounds (inclusive) on
    expected trades per bar (`trades x prob`), bars and spread / volatility;
    the other keys must equal the design's value, with `tick: None` meaning
    no tick grid.
    """
    for key, required in region.items():
        if key == "min_trades_per_bar":
            ok = row["trades_per_bar_expected"] >= required
        elif key == "min_n_bars":
            ok = row["n_bars"] >= required
        elif key == "min_spread_to_volatility":
            ok = row["spread_to_volatility"] >= required
        elif key == "tick":
            tick = row["tick"]
            has_tick = tick is not None and not pd.isna(tick)
            ok = (not has_tick) if required is None else (has_tick and tick == required)
        elif key in ("auction_open", "auction_close"):
            ok = bool(row[key]) == required
        elif key == "alpha":
            ok = row["alpha"] == required
        else:
            raise KeyError(f"unknown region condition {key!r}")
        if not ok:
            return False
    return True


def _passed(value: float, low: float, high: float) -> bool:
    """Inclusive bounds; NaN bound = no bound; NaN value never passes."""
    if pd.isna(value):
        return False
    return (pd.isna(low) or value >= low) and (pd.isna(high) or value <= high)


def _row(criterion, priority, design, statistic_key, value, low, high, se, n_trials):
    row = {
        "criterion": criterion,
        "priority": priority,
        "experiment": design.get("experiment", "reference"),
        "cell": design.get("cell", -1),
        **{col: design.get(col, np.nan) for col in VERDICT_DESIGN_COLUMNS},
        "statistic": STATISTICS[statistic_key],
        "value": value,
        "threshold_low": low,
        "threshold_high": high,
        "se": se,
        "n_trials": n_trials,
    }
    row["passed"] = _passed(value, low, high)
    return row


def score_summaries(summaries: pd.DataFrame) -> pd.DataFrame:
    """
    Verdict rows for the prediction and rho_hat criteria.

    `summaries` is the concatenation of experiment summary tables (the
    output of `extension.experiments.summarize`).
    """
    rows = []
    edge_rows = summaries[summaries["estimator"] == "EDGE"]
    for _, s in edge_rows.iterrows():
        key = s["prediction"]
        if key is None or pd.isna(key):
            continue
        if not in_region(s, criteria.PREDICTION_CHECK_REGION):
            continue
        ratio = s["mean_s2"] / s["mean_predicted_s2"]
        rows.append(
            _row(
                f"prediction_{key}",
                criteria.PREDICTIONS[key]["priority"],
                s,
                "prediction",
                abs(ratio - 1.0),
                np.nan,
                criteria.PREDICTION_MAX_REL_ERROR_S2,
                s["se_s2"] / abs(s["mean_predicted_s2"]),
                s["n_trials"],
            )
        )

    lo, hi = criteria.RHO_HAT_COVERAGE_RANGE
    rho_rows = summaries[summaries["estimator"] == "rho_hat"]
    for _, s in rho_rows.iterrows():
        if not in_region(s, criteria.APPLICABLE_REGION):
            continue
        n_valid = s["n_valid"]
        # SE of a sample median ~ sqrt(pi / 2) * sd / sqrt(n) (normal case).
        se_median = (
            np.sqrt(np.pi / 2.0) * s["sd"] / np.sqrt(n_valid) if n_valid else np.nan
        )
        rows.append(
            _row(
                "rho_hat_median_bias",
                1,
                s,
                "rho_hat_median_bias",
                abs(s["median_bias"]),
                np.nan,
                criteria.RHO_HAT_MAX_ABS_MEDIAN_BIAS,
                se_median,
                s["n_trials"],
            )
        )
        cov = s["coverage"]
        rows.append(
            _row(
                "rho_hat_coverage",
                1,
                s,
                "rho_hat_coverage",
                cov,
                lo,
                hi,
                np.sqrt(cov * (1.0 - cov) / s["n_trials"]),
                s["n_trials"],
            )
        )
    return pd.DataFrame(rows, columns=VERDICT_COLUMNS)


def edge_vs_bidask_max_abs_diff(fixtures_dir: Path = FIXTURES_DIR) -> float:
    """
    Largest |estimators.edge - bidask.edge| on the reference data.

    NaN in both counts as agreement; NaN in only one counts as infinite.
    """
    import bidask

    from estimators import edge

    full = pd.read_csv(fixtures_dir / "ohlc.csv")
    samples = [full, pd.read_csv(fixtures_dir / "ohlc-miss.csv"), full.iloc[:10]]
    worst = 0.0
    for data in samples:
        for sign in (False, True):
            ours = edge(data.Open, data.High, data.Low, data.Close, sign=sign)
            theirs = bidask.edge(data.Open, data.High, data.Low, data.Close, sign=sign)
            if np.isnan(ours) and np.isnan(theirs):
                continue
            diff = abs(ours - theirs)
            worst = max(worst, diff if np.isfinite(diff) else np.inf)
    return float(worst)


def build_verdicts(summaries: pd.DataFrame, bidask_diff: float) -> pd.DataFrame:
    """All verdict rows: the bidask check first, then the experiment criteria."""
    reference = pd.DataFrame(
        [
            _row(
                "edge_vs_bidask",
                1,
                {},
                "edge_vs_bidask",
                bidask_diff,
                np.nan,
                criteria.EDGE_VS_BIDASK_ABS_TOL,
                np.nan,
                0,
            )
        ],
        columns=VERDICT_COLUMNS,
    )
    verdicts = pd.concat([reference, score_summaries(summaries)], ignore_index=True)
    return verdicts.astype(
        {
            "priority": int,
            "cell": int,
            "n_trials": int,
            "passed": bool,
            "value": float,
            "threshold_low": float,
            "threshold_high": float,
            "se": float,
        }
    )


def load_summaries(output_dir: Path) -> pd.DataFrame:
    """Concatenate the summaries of the scored experiments (not e1p)."""
    parts = [
        pd.read_parquet(output_paths(name, output_dir)[0])
        for name in SCORED_EXPERIMENTS
    ]
    return pd.concat(parts, ignore_index=True)


def main() -> None:
    output_dir = Path(str(config("OUTPUT_DIR"))) / "extension"
    verdicts = build_verdicts(load_summaries(output_dir), edge_vs_bidask_max_abs_diff())
    verdicts.to_parquet(output_dir / VERDICTS_FILE, index=False)

    tally = verdicts.groupby("criterion", sort=False)["passed"].agg(["sum", "size"])
    for criterion, (n_pass, n_rows) in tally.iterrows():
        print(f"{criterion}: passed in {n_pass} of {n_rows}")
    print(f"Wrote {VERDICTS_FILE} to {output_dir}")


if __name__ == "__main__":
    main()
