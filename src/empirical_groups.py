"""Shared size and quantile conventions for JFE Figure 5 and Table 4.

Both captions (pp. 11-12) sort stocks by capitalization in their last observed
period. Use the final CRSP row in each reporting window, including unmatched
months; never backfill a missing final value. Ties remain together. The paper
does not specify these missing-data and tie conventions.
"""

import numpy as np
import pandas as pd

from settings import CRSP_CORE_END, PAPER_SAMPLE_END, TAQ_BENCHMARK_END, TAQ_BENCHMARK_START


def window_bounds(window):
    """Calendar bounds shared by the empirical size groupings."""
    end = pd.Timestamp(min(CRSP_CORE_END, TAQ_BENCHMARK_END))
    split = pd.Timestamp(PAPER_SAMPLE_END)
    return {
        "paper_window": (pd.Timestamp(TAQ_BENCHMARK_START), split),
        "extended": (pd.Timestamp(TAQ_BENCHMARK_START), end),
        "post_paper": ((split.to_period("M") + 1).start_time, end),
    }[window]


def last_observed_size(monthly_size, start=None, end=None):
    """Final CRSP row per stock within bounds, preserving missing final size."""
    size = monthly_size
    if start is not None:
        size = size.loc[size.month >= start]
    if end is not None:
        size = size.loc[size.month <= end]
    if size.duplicated(["permno", "month"]).any():
        raise ValueError("Duplicate PERMNO-month in monthly size inputs")
    last = (
        size.sort_values(["permno", "month"])
        .groupby("permno").tail(1)[["permno", "month", "market_cap"]].copy()
    )
    last["market_cap"] = last.market_cap.where(
        np.isfinite(last.market_cap) & last.market_cap.gt(0)
    )
    return last


def quantile_groups(values, n_groups):
    """Equal-stock quantiles, keeping ties in the lower bucket and empty bins."""
    good = values.where(np.isfinite(values)).dropna()
    out = pd.Series(pd.NA, index=values.index, dtype="Int64")
    probabilities = np.arange(1, n_groups) / n_groups
    cuts = (
        good.quantile(probabilities).to_numpy()
        if len(good) else np.full(n_groups - 1, np.nan)
    )
    if len(good):
        out.loc[good.index] = np.searchsorted(cuts, good.to_numpy(), side="left") + 1
    return out, cuts
