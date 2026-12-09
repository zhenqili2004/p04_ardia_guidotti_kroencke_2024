"""Check Table 3's complete update window and write a result-based conclusion.

Reads the saved matched panel, tables and upstream validation; never queries
WRDS. Missing months, stale tables or failed data validation stop completion.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from analyze_crsp_taq import split_windows, window_table3
from empirical_sample import TABLE3_METHODS as METHODS, table3_sample
from report_io import write_json
from settings import (
    CRSP_CORE_END,
    PAPER_SAMPLE_END,
    TAQ_BENCHMARK_END,
    TAQ_BENCHMARK_START,
    config,
)


def validate_update(panel, tables, taq_validation):
    """Require every configured month and tables calculated from this panel."""
    start = pd.Timestamp(TAQ_BENCHMARK_START).to_period("M")
    split = pd.Timestamp(PAPER_SAMPLE_END).to_period("M")
    end = pd.Timestamp(min(CRSP_CORE_END, TAQ_BENCHMARK_END)).to_period("M")
    if end <= split:
        raise ValueError("The configured window contains no update months")
    if panel.duplicated(["permno", "month"]).any():
        raise ValueError("Duplicate PERMNO-month keys in the matched panel")
    if panel.month.isna().any() or not panel.month.dt.is_month_end.all():
        raise ValueError("Panel dates must be nonmissing calendar month-ends")
    panel = table3_sample(panel)
    if not np.isfinite(panel[[*METHODS, "hj"]].to_numpy()).all():
        raise ValueError("The common sample contains nonfinite spreads")
    if (panel[[*METHODS, "hj"]] < 0).any().any():
        raise ValueError("The common sample contains negative final spreads")
    for name in ["crsp_coverage_pass", "link_agreement_pass", "median_hj_to_qs_pass"]:
        if taq_validation.get(name) is not True:
            raise ValueError(f"TAQ data validation did not pass: {name}")

    bounds = {
        "paper_window": (start, split),
        "extended": (start, end),
        "post_paper": (split + 1, end),
    }
    summary = {}
    for name, sub in split_windows(panel).items():
        expected_months = pd.period_range(*bounds[name], freq="M")
        actual_months = pd.PeriodIndex(
            sub.month.dt.to_period("M").unique()
        ).sort_values()
        if not actual_months.equals(expected_months):
            missing = expected_months.difference(actual_months).astype(str).tolist()
            extra = actual_months.difference(expected_months).astype(str).tolist()
            raise ValueError(
                f"Incomplete {name}: missing months {missing}; extra {extra}"
            )
        expected = window_table3(sub, name)
        actual = tables[name].copy()
        for frame in (actual, expected):
            for column in ["sample_start", "sample_end"]:
                frame[column] = frame[column].astype(str)
            # CSV represents the benchmark's missing log count as NaN, while
            # the in-memory table uses nullable Int64 / pd.NA.
            frame["n_log"] = frame["n_log"].astype(float)
        pd.testing.assert_frame_equal(
            actual,
            expected,
            check_dtype=False,
            check_exact=False,
            rtol=1e-10,
            atol=1e-12,
            obj=f"Table 3 {name}",
        )
        summary[name] = {
            "months": len(actual_months),
            "stock_months": len(sub),
            "first_month": str(sub.month.min().date()),
            "last_month": str(sub.month.max().date()),
        }
    return {"passed": True, "windows": summary, "methods": list(METHODS.values())}


def update_caption(table):
    """State the observed winners without assuming EDGE wins the update."""
    estimates = table.loc[table.Estimator.isin(METHODS.values())].set_index("Estimator")
    winners = []
    edge_leads = 0
    for metric, label, maximize in [
        ("CorP (%)", "Pearson correlation", True),
        ("CorS (%)", "Spearman correlation", True),
        ("MAPE (%)", "log-spread MAPE", False),
        ("RMSE", "log-spread RMSE", False),
    ]:
        values = estimates[metric]
        if not np.isfinite(values.to_numpy()).all():
            raise ValueError(f"Cannot summarize nonfinite update metric: {metric}")
        best = values.max() if maximize else values.min()
        names = "/".join(values.index[values == best])
        edge_leads += int(values.loc["EDGE"] == best)
        winners.append(f"{label}: {names}")
    first = table.iloc[0]
    start, end = pd.Timestamp(first.sample_start), pd.Timestamp(first.sample_end)
    lead_count = "all four" if edge_leads == 4 else f"{edge_leads} of the four"
    return (
        f"From {start:%B %Y} through {end:%B %Y}, Table 3 evaluates "
        f"{int(first.n_stock_months):,} matched stock-months after the paper's "
        f"sample ends. Among the {len(estimates)} implemented Table 3 estimators, "
        f"EDGE retains a lead or tie on {lead_count} comparison "
        "criteria (leaders: "
        + "; ".join(winners)
        + ")."
    )


def main():
    """Validate saved outputs; invalidate an old success marker before checking."""
    out = Path(config("OUTPUT_DIR")) / "crsp_taq"
    out.mkdir(parents=True, exist_ok=True)
    for name in ["update_validation.json", "update_caption.txt"]:
        (out / name).unlink(missing_ok=True)
    monthly = json.loads(
        (Path(config("OUTPUT_DIR")) / "crsp_monthly/validation.json").read_text()
    )
    if monthly.get("failures") != []:
        raise ValueError("Monthly CRSP validation is missing or has failures")
    taq = json.loads((Path(config("OUTPUT_DIR")) / "taq/validation.json").read_text())
    panel = pd.read_parquet(Path(config("DATA_DIR")) / "crsp_taq/panel.parquet")
    tables = {
        name: pd.read_csv(out / f"table3_{name}.csv")
        for name in ["paper_window", "extended", "post_paper"]
    }
    result = validate_update(panel, tables, taq)
    caption = update_caption(tables["post_paper"])
    (out / "update_caption.txt").write_text(caption + "\n")
    write_json(out / "update_validation.json", result)
    print(caption)


if __name__ == "__main__":
    main()
