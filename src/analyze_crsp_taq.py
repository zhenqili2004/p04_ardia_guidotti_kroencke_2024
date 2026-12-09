"""Empirical comparison against the HJ benchmark: Table 3 and Figures 4-5.

* Table 3: all eight estimators on their shared finite sample, plus HJ;
  Pearson and Spearman correlation with HJ, MAPE and RMSE on log spreads,
  and the fraction of non-positive estimates (FNPE).
* Figure 4: cross-sectional Pearson correlation with HJ, month by month.
* Figure 5: time-series (pooled) Pearson correlation with HJ by size decile,
  where deciles sort stocks by market capitalization at their last observation.

Every exhibit is produced for three sample windows (``WINDOWS``):

* ``paper_window``: months up to ``PAPER_SAMPLE_END`` (December 2021, the end of
  the paper's sample), for comparison with the paper's Tables 3-4.
* ``extended``: every month the data cover, up to the earlier of
  ``TAQ_BENCHMARK_END`` and ``CRSP_CORE_END``.
* ``post_paper``: months after ``PAPER_SAMPLE_END`` only, which asks whether
  the paper's ranking holds out of sample. It is empty whenever the earlier
  of ``CRSP_CORE_END`` and ``TAQ_BENCHMARK_END`` is not after
  ``PAPER_SAMPLE_END``.

Each table carries ``window``, ``sample_start``, ``sample_end`` and
``n_stock_months`` columns, so a stale or truncated output is visible. ``N`` is
the window's stock-months, ``n_valid`` the estimator's non-missing months
(equal to ``N`` because the panel is the common sample, recorded so a change
there would show) and ``n_log`` the months with a positive estimate, on which
MAPE and RMSE are computed.

``table3_four_method_<window>.csv`` preserves the previous four-method
comparison. ``table3_sample_counts.csv`` reports component-related sample loss.
Figures 4-5 use the same eight-method sample as Table 3, plotting four lines.

``table3_diffs_<window>.csv`` sets each cell against the paper's Table 3
(``simulations.paper_values_empirical``) with a difference and an i.i.d.
standard error; see ``table3_diffs`` for what that SE can and cannot say.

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

from empirical_groups import last_observed_size, quantile_groups, window_bounds  # noqa: E402
from empirical_sample import TABLE3_METHODS, table3_sample  # noqa: E402
from report_io import write_chart_html, write_json  # noqa: E402
from settings import PAPER_SAMPLE_END, config  # noqa: E402
from simulations.paper_values_empirical import (  # noqa: E402
    TABLE3 as PAPER_TABLE3,
    TABLE3_COLUMNS as PAPER_COLUMNS,
    TABLE3_HJ as PAPER_HJ,
)

METHODS = {"edge": "EDGE", "ar": "AR", "cs": "CS", "roll": "ROLL"}
BENCHMARK = "hj"
WINDOWS = ("paper_window", "extended", "post_paper")
WINDOW_LABELS = {
    "paper_window": "paper window",
    "extended": "extended window",
    "post_paper": "post-paper-sample window",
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
    "n_valid",
    "n_log",
]


def log_errors(est, bench):
    """MAPE (%) and RMSE of log spreads on months with positive values."""
    ok = (est > 0) & (bench > 0)
    le, lb = np.log(est[ok]), np.log(bench[ok])
    mape = 100 * np.mean(np.abs(le - lb) / np.abs(lb))
    rmse = np.sqrt(np.mean((le - lb) ** 2))
    return mape, rmse


def table3(panel, bench=BENCHMARK, methods=None):
    """One row per estimator plus the benchmark, in the paper's column order."""
    methods = TABLE3_METHODS if methods is None else methods
    if not np.isfinite(panel[[*methods, bench]].to_numpy()).all():
        raise ValueError("Table 3 requires a shared finite sample for every method")
    rows = []
    b = panel[bench]
    for col, label in methods.items():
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
                "n_valid": int(x.notna().sum()),
                "n_log": int(((x > 0) & (b > 0)).sum()),
            }
        )
    rows.append(
        {
            "Estimator": "HJ",
            "N": len(b),
            "Mean (%)": 100 * b.mean(),
            "Med (%)": 100 * b.median(),
            "Sd (%)": 100 * b.std(),
            "n_valid": int(b.notna().sum()),
        }
    )
    return pd.DataFrame(rows).astype({"n_valid": "Int64", "n_log": "Int64"})


# Our Table 3 column -> the paper's name in ``paper_values_empirical``.
DIFF_METRICS = {
    "N": "N",
    "Mean (%)": "Mean",
    "Med (%)": "Med",
    "Sd (%)": "Sd",
    "CorP (%)": "Cor_P",
    "CorS (%)": "Cor_S",
    "MAPE (%)": "MAPE",
    "RMSE": "RMSE",
    "FNPE (%)": "FNPE",
}
DIFF_COLUMNS = [
    "window",
    "estimator",
    "metric",
    "ours",
    "paper",
    "diff",
    "combined_se",
    "diff_se",
    "se_method",
]


def _combined_se(metric, ours, paper, sd_ours, sd_paper, n_ours, n_paper):
    """i.i.d. standard error of (ours - paper) for one cell, and its method.

    Mean: sqrt(sd_o^2/n_o + sd_p^2/n_p). Pearson/Spearman: delta-method
    Fisher-z, se(r) = (1 - r^2)/sqrt(n - 3), applied to Spearman as an
    approximation. FNPE: binomial. Median, Sd, MAPE, RMSE and N: none, because
    their sampling SE needs the paper's micro data.
    """
    if metric == "Mean (%)":
        return np.sqrt(sd_ours**2 / n_ours + sd_paper**2 / n_paper), "mean"
    if metric in ("CorP (%)", "CorS (%)"):
        ro, rp = ours / 100, paper / 100
        se = np.sqrt((1 - ro**2) ** 2 / (n_ours - 3) + (1 - rp**2) ** 2 / (n_paper - 3))
        return 100 * se, "fisher_z"
    if metric == "FNPE (%)":
        po, pp = ours / 100, paper / 100
        return 100 * np.sqrt(po * (1 - po) / n_ours + pp * (1 - pp) / n_paper), (
            "binomial"
        )
    return np.nan, "none"


def table3_diffs(t3, window):
    """Each Table 3 cell against the paper's full-sample (1993-2021) value.

    ``diff_se`` = diff / combined_se. Read it with two caveats. The SEs
    treat stock-months as independent, ignoring correlation within stocks
    and months, so they are far too small. And the paper's sample starts in
    1993, so a large ``diff_se`` mostly measures the different sample period,
    not a replication error. Panel B of Table 4 is the like-for-like check.
    """
    rows = []
    for _, r in t3.iterrows():
        est = r["Estimator"]
        if est == "HJ":
            paper_row = {k: PAPER_HJ.get(k) for k in PAPER_COLUMNS}
        elif est in PAPER_TABLE3:
            paper_row = dict(zip(PAPER_COLUMNS, PAPER_TABLE3[est]))
        else:
            continue
        for ours_col, paper_col in DIFF_METRICS.items():
            ours, paper = r.get(ours_col), paper_row.get(paper_col)
            if ours is None or paper is None or pd.isna(ours):
                continue
            se, method = _combined_se(
                ours_col,
                ours,
                paper,
                r["Sd (%)"],
                paper_row["Sd"],
                r["N"],
                paper_row["N"],
            )
            diff = ours - paper
            rows.append(
                {
                    "window": window,
                    "estimator": est,
                    "metric": ours_col,
                    "ours": ours,
                    "paper": paper,
                    "diff": diff,
                    "combined_se": se,
                    "diff_se": diff / se if se and np.isfinite(se) else np.nan,
                    "se_method": method,
                }
            )
    return pd.DataFrame(rows, columns=DIFF_COLUMNS)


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
    deciles, _ = quantile_groups(caps, 10)
    return panel.permno.map(deciles).astype("Int64")


def decile_corr(panel, bench=BENCHMARK):
    """Pooled Pearson correlation within each size decile (Figure 5)."""
    d = panel.dropna(subset=["size_decile"])
    if d.empty:
        return pd.DataFrame(
            index=pd.Index(range(1, 11), name="size_decile"),
            columns=list(METHODS.values()), dtype=float,
        )
    return d.groupby("size_decile")[[*METHODS, bench]].apply(
        lambda g: pd.Series({METHODS[c]: g[c].corr(g[bench]) for c in METHODS})
    ).reindex(range(1, 11))


def split_windows(panel, paper_end=PAPER_SAMPLE_END):
    """Panel subsets for each name in ``WINDOWS``, split at ``paper_end``."""
    in_paper = panel.month <= pd.Timestamp(paper_end)
    return {
        "paper_window": panel.loc[in_paper].reset_index(drop=True),
        "extended": panel.reset_index(drop=True),
        "post_paper": panel.loc[~in_paper].reset_index(drop=True),
    }


def window_table3(sub, window, methods=None):
    """Table 3 for one window, with the window and its realized sample attached.

    An empty window (e.g. the update before CRSP is extended) gives a
    table with the identifying columns and no estimator rows.
    """
    if sub.empty:
        t3 = pd.DataFrame(columns=TABLE3_COLUMNS)
        start = end = None
    else:
        t3 = table3(sub, methods=methods)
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
            f"Table 3, {label}: no matched stock-months with a finite HJ "
            "benchmark and all eight finite estimator values in this window."
        )
    best = t3.sort_values("CorP (%)", ascending=False).iloc[0]
    return (
        f"Stock-month spread estimates from daily CRSP prices versus the HJ "
        f"benchmark, {label}, {period_text(sub)} ({len(sub):,} matched "
        f"stock-months shared by all eight estimators; final zeros retained). "
        f"{best.Estimator} has the highest Pearson correlation "
        f"with HJ ({best['CorP (%)']:.1f}%). FNPE is the share of zero "
        f"estimates. Deviation from the paper: its MAPE and RMSE are defined in "
        f"Internet Appendix I.4, which we do not have. We compute both on log "
        f"spreads, MAPE = mean |log S_hat - log HJ| / |log HJ| and "
        f"RMSE = sqrt(mean (log S_hat - log HJ)^2), using only months with a "
        f"positive estimate, so our values are not directly comparable to the "
        f"paper's."
    )


def fig4_caption(cs, period, paper_end=PAPER_SAMPLE_END):
    """EDGE's monthly win rate, split at ``paper_end`` when later months exist."""
    wins = cs.idxmax(axis=1) == "EDGE"
    in_paper = cs.index <= pd.Timestamp(paper_end)
    caption = (
        f"Month-by-month cross-sectional Pearson correlation between each "
        f"estimator and HJ, {period}. EDGE has the highest correlation in "
        f"{100 * wins[in_paper].mean():.0f}% of the {int(in_paper.sum())} months "
        f"up to {paper_end:%B %Y}"
    )
    if (~in_paper).any():
        caption += (
            f" and in {100 * wins[~in_paper].mean():.0f}% of the "
            f"{int((~in_paper).sum())} months after it (dashed line)"
        )
    return caption + "."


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
    write_chart_html(fig, path.with_suffix(".html"))
    plt.close(fig)


def main():
    data = Path(config("DATA_DIR"))
    out = Path(config("OUTPUT_DIR")) / "crsp_taq"
    out.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(data / "crsp_taq" / "panel.parquet")
    windows = split_windows(panel)
    monthly_size = pd.read_parquet(data / "crsp_daily/clean/monthly_size.parquet")

    summary = {}
    sample_counts = []
    shared_panel = table3_sample(panel)
    table3_windows = split_windows(shared_panel)
    for window, sub in windows.items():
        eight = table3_windows[window]
        # Keep the prior comparison explicitly, so a sample change is auditable.
        window_table3(sub, window, methods=METHODS).to_csv(
            out / f"table3_four_method_{window}.csv", index=False
        )
        sample_counts.append({
            "window": window, "four_method_stock_months": len(sub),
            "eight_method_stock_months": len(eight),
            "dropped_for_components": len(sub) - len(eight),
        })
        t3 = window_table3(eight, window)
        t3.to_csv(out / f"table3_{window}.csv", index=False)
        t3.drop(columns=["window"]).to_latex(
            out / f"table3_{window}.tex", index=False, float_format="%.2f", na_rep="--"
        )
        table3_diffs(t3, window).to_csv(out / f"table3_diffs_{window}.csv", index=False)
        rows = t3.loc[t3.Estimator != "HJ"]
        (out / f"table3_{window}_caption.txt").write_text(
            table3_caption(eight, rows, window)
        )
        summary[window] = {
            "stock_months": len(eight),
            "four_method_stock_months": len(sub),
            "dropped_for_components": len(sub) - len(eight),
            "permnos": int(eight.permno.nunique()),
            "first_month": str(eight.month.min().date()) if len(eight) else None,
            "last_month": str(eight.month.max().date()) if len(eight) else None,
            "edge_corr_hj": float(eight.edge.corr(eight.hj)) if len(eight) else None,
        }
        if not sub.empty:
            print(f"\n{WINDOW_LABELS[window]}, {period_text(sub)}")
            print(t3.drop(columns=["window"]).round(2).to_string(index=False))

    pd.DataFrame(sample_counts).to_csv(out / "table3_sample_counts.csv", index=False)

    # Figure 4: one line per estimator over the whole span, marked at the
    # paper's sample end; EDGE's win rate is reported per window.
    cs = cross_sectional_corr(shared_panel)
    cs.to_csv(out / "fig4_cross_sectional_corr.csv")
    has_post = not table3_windows["post_paper"].empty
    plot_lines(
        cs * 100,
        "Cross-sectional correlation with HJ (%)",
        out / "fig4.pdf",
        vline=pd.Timestamp(PAPER_SAMPLE_END) if has_post else None,
        vline_label="end of paper sample" if has_post else None,
    )
    (out / "fig4_caption.txt").write_text(
        fig4_caption(cs, period_text(shared_panel))
        + " All eight estimators share the eligible sample; four are plotted."
    )

    # Figure 5: size deciles within each window, ranked by each stock's last
    # market cap inside that window. fig5.pdf is the paper window and
    # fig5_extended.pdf the full span; the post-paper window (empty if the data
    # end by PAPER_SAMPLE_END) gets its decile table only.
    for window, sub in table3_windows.items():
        if sub.empty:
            dc = pd.DataFrame(columns=list(METHODS.values()))
            dc.index.name = "size_decile"
        else:
            sub = sub.assign(size_decile=size_deciles(
                sub, last_observed_size(monthly_size, *window_bounds(window))
            ))
            dc = decile_corr(sub)
        summary[window]["figure5_excluded_for_size"] = (
            int(sub.size_decile.isna().sum()) if not sub.empty else 0
        )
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
        defined = dc.dropna(how="all")
        top = (defined.idxmax(axis=1) == "EDGE").sum()
        (out / f"{name}_caption.txt").write_text(
            f"Pooled Pearson correlation between each estimator and HJ within "
            f"size deciles, {WINDOW_LABELS[window]}, {period_text(sub)}. EDGE "
            f"has the highest correlation in {top} of {len(defined)} defined deciles. "
            "All eight estimators share the eligible sample; four are plotted. "
            "Size uses the final CRSP month within the window, including unmatched months; "
            "missing final capitalization is excluded without backfill and ties stay together. "
            f"Excluded for size: {int(sub.size_decile.isna().sum()) if not sub.empty else 0} stock-months."
        )
    write_json(out / "summary.json", summary)


if __name__ == "__main__":
    main()
