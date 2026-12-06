"""Empirical comparison against the HJ benchmark: Table 3 and Figures 4-5.

* Table 3: summary statistics of each estimator and HJ, Pearson and Spearman
  correlation with HJ, MAPE and RMSE on log spreads, and the fraction of
  non-positive estimates (FNPE).
* Figure 4: cross-sectional Pearson correlation with HJ, month by month.
* Figure 5: time-series (pooled) Pearson correlation with HJ by size decile,
  where deciles sort stocks by market capitalization at their last observation.

Every exhibit is produced for three sample windows (``WINDOWS``):

* ``paper_window``: months up to ``PAPER_SAMPLE_END`` (December 2021, the end of
  the paper's sample), for comparison with the paper's Tables 3-4.
* ``extended``: every month the data cover, up to the earlier of
  ``TAQ_BENCHMARK_END`` and ``CRSP_CORE_END``.
* ``post_paper``: months after ``PAPER_SAMPLE_END`` only, which asks whether
  the paper's ranking holds out of sample. It is empty until Part B's CRSP
  window extends past 2021.

Each table carries ``window``, ``sample_start``, ``sample_end`` and
``n_stock_months`` columns, so a stale or truncated output is visible.

MAPE and RMSE follow the paper's description of log-spread errors (Internet
Appendix I.4 is not in our copy): MAPE = mean |log S_hat - log S| / |log S|,
RMSE = sqrt(mean (log S_hat - log S)^2), computed on stock-months where the
estimate is positive, since the log of a zero estimate is undefined. The share
of such months is FNPE, reported alongside. Captions are generated from the
numbers so that every statistic in the report comes from code.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from pull_crsp_daily import write_json  # noqa: E402
from settings import PAPER_SAMPLE_END, config  # noqa: E402

METHODS = {"edge": "EDGE", "ar": "AR", "cs": "CS", "roll": "ROLL"}
BENCHMARK = "hj"
WINDOWS = ("paper_window", "extended", "post_paper")
WINDOW_LABELS = {
    "paper_window": "paper window",
    "extended": "extended window",
    "post_paper": "post-publication window",
}
TABLE3_COLUMNS = [
    "Estimator",
    "N",
    "Mean (%)",
    "Med (%)",
    "Sd (%)",
    "CorP (%)",
    "CorS (%)",
    "MAPE (%)",
    "RMSE",
    "FNPE (%)",
]


def log_errors(est, bench):
    """MAPE (%) and RMSE of log spreads on months with positive values."""
    ok = (est > 0) & (bench > 0)
    le, lb = np.log(est[ok]), np.log(bench[ok])
    mape = 100 * np.mean(np.abs(le - lb) / np.abs(lb))
    rmse = np.sqrt(np.mean((le - lb) ** 2))
    return mape, rmse


def table3(panel, bench=BENCHMARK):
    """One row per estimator plus the benchmark, in the paper's column order."""
    rows = []
    b = panel[bench]
    for col, label in METHODS.items():
        x = panel[col]
        mape, rmse = log_errors(x.to_numpy(), b.to_numpy())
        rows.append(
            {
                "Estimator": label,
                "N": len(x),
                "Mean (%)": 100 * x.mean(),
                "Med (%)": 100 * x.median(),
                "Sd (%)": 100 * x.std(),
                "CorP (%)": 100 * x.corr(b),
                "CorS (%)": 100 * x.corr(b, method="spearman"),
                "MAPE (%)": mape,
                "RMSE": rmse,
                "FNPE (%)": 100 * (x <= 0).mean(),
            }
        )
    rows.append(
        {
            "Estimator": "HJ",
            "N": len(b),
            "Mean (%)": 100 * b.mean(),
            "Med (%)": 100 * b.median(),
            "Sd (%)": 100 * b.std(),
        }
    )
    return pd.DataFrame(rows)


def cross_sectional_corr(panel, bench=BENCHMARK, min_stocks=30):
    """Pearson correlation across stocks within each month (Figure 4)."""

    def corr(g):
        return pd.Series({METHODS[c]: g[c].corr(g[bench]) for c in METHODS})

    grouped = panel.groupby("month")
    out = grouped[[*METHODS, bench]].apply(corr)
    return out.loc[grouped.size() >= min_stocks]


def size_deciles(panel, last_size):
    """Decile 1 = smallest, by each stock's last observed market cap."""
    s = last_size.drop_duplicates("permno", keep="last").set_index("permno")
    caps = s.market_cap.reindex(panel.permno.unique()).dropna()
    deciles = pd.qcut(caps.rank(method="first"), 10, labels=range(1, 11))
    return panel.permno.map(deciles).astype("Int64")


def decile_corr(panel, bench=BENCHMARK):
    """Pooled Pearson correlation within each size decile (Figure 5)."""
    d = panel.dropna(subset=["size_decile"])
    return d.groupby("size_decile")[[*METHODS, bench]].apply(
        lambda g: pd.Series({METHODS[c]: g[c].corr(g[bench]) for c in METHODS})
    )


def last_observed_size(panel):
    """Each stock's market cap in its last month of ``panel`` (one row per PERMNO).

    Taken from the window's own sample, so the paper-window deciles do not use
    market caps from after the window ends.
    """
    caps = panel.dropna(subset=["market_cap"]).sort_values(["permno", "month"])
    return caps.groupby("permno").tail(1)[["permno", "market_cap"]]


def split_windows(panel, paper_end=PAPER_SAMPLE_END):
    """Panel subsets for each name in ``WINDOWS``, split at ``paper_end``."""
    in_paper = panel.month <= pd.Timestamp(paper_end)
    return {
        "paper_window": panel.loc[in_paper].reset_index(drop=True),
        "extended": panel.reset_index(drop=True),
        "post_paper": panel.loc[~in_paper].reset_index(drop=True),
    }


def window_table3(sub, window):
    """Table 3 for one window, with the window and its realized sample attached.

    An empty window (e.g. post-publication before CRSP is extended) gives a
    table with the identifying columns and no estimator rows.
    """
    if sub.empty:
        t3 = pd.DataFrame(columns=TABLE3_COLUMNS)
        start = end = None
    else:
        t3 = table3(sub)
        start, end = sub.month.min().date(), sub.month.max().date()
    t3.insert(0, "window", window)
    t3["sample_start"] = start
    t3["sample_end"] = end
    t3["n_stock_months"] = len(sub)
    return t3


def period_text(sub):
    return f"{sub.month.min():%B %Y} to {sub.month.max():%B %Y}"


def table3_caption(sub, t3, window):
    label = WINDOW_LABELS[window]
    if sub.empty:
        return (
            f"Table 3, {label}: no matched stock-months after "
            f"{PAPER_SAMPLE_END:%B %Y} in this run, because Part B's CRSP "
            f"estimates end there. The table fills in once CRSP_CORE_END moves "
            f"past {PAPER_SAMPLE_END:%Y}."
        )
    best = t3.sort_values("CorP (%)", ascending=False).iloc[0]
    return (
        f"Stock-month spread estimates from daily CRSP prices versus the HJ "
        f"benchmark, {label}, {period_text(sub)} ({len(sub):,} matched "
        f"stock-months). {best.Estimator} has the highest Pearson correlation "
        f"with HJ ({best['CorP (%)']:.1f}%). FNPE is the share of zero "
        f"estimates. Deviation from the paper: its MAPE and RMSE are defined in "
        f"Internet Appendix I.4, which we do not have. We compute both on log "
        f"spreads, MAPE = mean |log S_hat - log HJ| / |log HJ| and "
        f"RMSE = sqrt(mean (log S_hat - log HJ)^2), using only months with a "
        f"positive estimate, so our values are not directly comparable to the "
        f"paper's."
    )


def plot_lines(frame, ylabel, path, xlabel=None, vline=None, vline_label=None):
    fig, ax = plt.subplots(figsize=(8, 4))
    for col in frame:
        ax.plot(frame.index, frame[col], label=col, lw=1.4 if col == "EDGE" else 1)
    if vline is not None:
        ax.axvline(vline, color="gray", ls="--", lw=1, label=vline_label)
    ax.set_ylabel(ylabel)
    if xlabel:
        ax.set_xlabel(xlabel)
    ax.grid(alpha=0.3)
    ax.legend(ncol=4, frameon=False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    data = Path(config("DATA_DIR"))
    out = Path(config("OUTPUT_DIR")) / "crsp_taq"
    out.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(data / "crsp_taq" / "panel.parquet")
    windows = split_windows(panel)

    summary = {}
    for window, sub in windows.items():
        t3 = window_table3(sub, window)
        t3.to_csv(out / f"table3_{window}.csv", index=False)
        t3.drop(columns=["window"]).to_latex(
            out / f"table3_{window}.tex", index=False, float_format="%.2f", na_rep="--"
        )
        rows = t3.loc[t3.Estimator != "HJ"]
        (out / f"table3_{window}_caption.txt").write_text(
            table3_caption(sub, rows, window)
        )
        summary[window] = {
            "stock_months": len(sub),
            "permnos": int(sub.permno.nunique()),
            "first_month": str(sub.month.min().date()) if len(sub) else None,
            "last_month": str(sub.month.max().date()) if len(sub) else None,
            "edge_corr_hj": float(sub.edge.corr(sub.hj)) if len(sub) else None,
        }
        if not sub.empty:
            print(f"\n{WINDOW_LABELS[window]}, {period_text(sub)}")
            print(t3.drop(columns=["window"]).round(2).to_string(index=False))

    # Figure 4: one line per estimator over the whole span, marked at the
    # paper's sample end; EDGE's win rate is reported per window.
    cs = cross_sectional_corr(panel)
    cs.to_csv(out / "fig4_cross_sectional_corr.csv")
    has_post = not windows["post_paper"].empty
    plot_lines(
        cs * 100,
        "Cross-sectional correlation with HJ (%)",
        out / "fig4.pdf",
        vline=pd.Timestamp(PAPER_SAMPLE_END) if has_post else None,
        vline_label="end of paper sample" if has_post else None,
    )
    wins = cs.idxmax(axis=1) == "EDGE"
    in_paper = cs.index <= pd.Timestamp(PAPER_SAMPLE_END)
    caption = (
        f"Month-by-month cross-sectional Pearson correlation between each "
        f"estimator and HJ, {period_text(panel)}. EDGE has the highest "
        f"correlation in {100 * wins[in_paper].mean():.0f}% of the "
        f"{int(in_paper.sum())} months up to {PAPER_SAMPLE_END:%B %Y}"
    )
    if has_post:
        caption += (
            f" and in {100 * wins[~in_paper].mean():.0f}% of the "
            f"{int((~in_paper).sum())} months after it (dashed line)"
        )
    (out / "fig4_caption.txt").write_text(caption + ".")

    # Figure 5: size deciles within each window, ranked by each stock's last
    # market cap inside that window. fig5.pdf is the paper window and
    # fig5_extended.pdf the full span; the post-publication window (empty until
    # CRSP is extended) gets its decile table only.
    for window, sub in windows.items():
        if sub.empty:
            dc = pd.DataFrame(columns=list(METHODS.values()))
            dc.index.name = "size_decile"
        else:
            sub = sub.assign(size_decile=size_deciles(sub, last_observed_size(sub)))
            dc = decile_corr(sub)
        dc.to_csv(out / f"fig5_size_decile_corr_{window}.csv")
        if window == "post_paper":
            continue
        name = "fig5" if window == "paper_window" else f"fig5_{window}"
        plot_lines(
            dc * 100,
            "Time-series correlation with HJ (%)",
            out / f"{name}.pdf",
            xlabel="Size decile (1 = smallest, by last observed market cap)",
        )
        top = (dc.idxmax(axis=1) == "EDGE").sum()
        (out / f"{name}_caption.txt").write_text(
            f"Pooled Pearson correlation between each estimator and HJ within "
            f"size deciles, {WINDOW_LABELS[window]}, {period_text(sub)}. EDGE "
            f"has the highest correlation in {top} of {len(dc)} deciles."
        )
    write_json(out / "summary.json", summary)


if __name__ == "__main__":
    main()
