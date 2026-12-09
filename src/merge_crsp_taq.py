"""Merge Part B's monthly CRSP spread estimates with the HJ benchmark.

Only stock-months that TAQ covers are kept: an estimate without a benchmark
cannot be evaluated. Following the paper (Section 5.1), a stock-month is also
dropped for every estimator when any estimator is missing, which is Part B's
``common_sample`` flag. Each step's losses are written to a counts table so the
sample can be traced from Part B's universe to Table 3. The saved panel
retains the core four-method sample and carries all component columns; Table 3
uses ``common_sample_8`` as required by its caption (local paper PDF p. 43).
"""

from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from clean_crsp_daily import save_parquet
from empirical_sample import TABLE3_METHODS, table3_sample
from settings import CRSP_CORE_END, TAQ_BENCHMARK_END, TAQ_BENCHMARK_START, config

METHODS = ["edge", "ar", "cs", "roll"]
CRSP_COLUMNS = [
    "permno",
    "month",
    *TABLE3_METHODS,
    "edge_s2",
    "edge_abs",
    "common_sample",
    "common_sample_8",
    "market_cap",
    "exchange_code",
    "n_hlc",
    "n_ohlc",
]
HJ_COLUMNS = ["hj", "hj_dw", "hj_sw", "qs", "n_taq_days", "n_trades"]


def load_crsp_months(monthly_dir, start=TAQ_BENCHMARK_START, end=None):
    """Part B estimates for the benchmark window, one row per PERMNO-month.

    ``end=None`` means the earlier of the TAQ and CRSP windows, read when
    called: TAQ can run ahead of Part B's CRSP extract, and months without an
    estimate cannot enter the comparison.
    """
    if end is None:
        end = min(TAQ_BENCHMARK_END, CRSP_CORE_END)
    frames = []
    for year in range(start.year, end.year + 1):
        path = Path(monthly_dir) / f"estimates_{year}.parquet"
        names = set(pq.read_schema(path).names)
        frames.append(
            pd.read_parquet(path, columns=[c for c in CRSP_COLUMNS if c in names])
        )
    crsp = pd.concat(frames, ignore_index=True)
    return crsp.loc[crsp.month.between(start, end)].reset_index(drop=True)


def merge_panel(crsp, hj):
    """Keep TAQ-covered, all-estimator stock-months; return panel and step counts."""
    counts = [("Part B stock-months in benchmark window", len(crsp))]
    both = crsp.merge(
        hj[["permno", "month", *HJ_COLUMNS]],
        on=["permno", "month"],
        how="inner",
        validate="one_to_one",
    )
    counts.append(("with a TAQ match", len(both)))
    both = both.loc[both.hj.notna()]
    counts.append(("with a finite HJ benchmark", len(both)))
    panel = both.loc[both.common_sample.astype(bool)].reset_index(drop=True)
    counts.append(("with all four estimators (Figures 4-5 sample)", len(panel)))
    # Preserve the four-method panel used by Figures 4-5 and coverage checks.
    # Table 3 applies its stricter intersection downstream. Record the loss here.
    eight = table3_sample(panel)
    counts.append(("with all eight estimators (Table 3 sample)", len(eight)))
    table = pd.DataFrame(counts, columns=["step", "stock_months"])
    table["dropped"] = (-table.stock_months.diff()).fillna(0).astype(int)
    return panel, table


def main():
    data = Path(config("DATA_DIR"))
    crsp = load_crsp_months(data / "crsp_daily" / "monthly")
    hj = pd.read_parquet(data / "taq" / "benchmark" / "hj_monthly.parquet")
    panel, table = merge_panel(crsp, hj)
    out = data / "crsp_taq"
    out.mkdir(parents=True, exist_ok=True)
    save_parquet(panel, out / "panel.parquet")
    report = Path(config("OUTPUT_DIR")) / "crsp_taq"
    report.mkdir(parents=True, exist_ok=True)
    table.to_csv(report / "sample_counts.csv", index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
