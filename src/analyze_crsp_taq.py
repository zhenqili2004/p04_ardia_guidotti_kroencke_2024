"""Empirical comparison against the HJ benchmark: Table 3 and Figures 4-5.

* Table 3: summary statistics of each estimator and HJ, Pearson and Spearman
  correlation with HJ, MAPE and RMSE on log spreads, and the fraction of
  non-positive estimates (FNPE).
* Figure 4: cross-sectional Pearson correlation with HJ, month by month.
* Figure 5: time-series (pooled) Pearson correlation with HJ by size decile,
  where deciles sort stocks by market capitalization at their last observation.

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
from settings import config  # noqa: E402

METHODS = {"edge": "EDGE", "ar": "AR", "cs": "CS", "roll": "ROLL"}
BENCHMARK = "hj"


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


def plot_lines(frame, ylabel, path, xlabel=None):
    fig, ax = plt.subplots(figsize=(8, 4))
    for col in frame:
        ax.plot(frame.index, frame[col], label=col, lw=1.4 if col == "EDGE" else 1)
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
    last = pd.read_parquet(data / "crsp_daily" / "clean" / "last_observed_size.parquet")
    panel["size_decile"] = size_deciles(panel, last)

    t3 = table3(panel)
    t3.to_csv(out / "table3.csv", index=False)
    t3.to_latex(out / "table3.tex", index=False, float_format="%.2f", na_rep="--")
    best = t3.iloc[:-1].sort_values("CorP (%)", ascending=False).iloc[0]
    period = f"{panel.month.min():%B %Y} to {panel.month.max():%B %Y}"
    (out / "table3_caption.txt").write_text(
        f"Stock-month spread estimates from daily CRSP prices versus the HJ "
        f"benchmark, {period} ({len(panel):,} matched stock-months). "
        f"{best.Estimator} has the highest Pearson correlation with HJ "
        f"({best['CorP (%)']:.1f}%). FNPE is the share of zero estimates. "
        f"Deviation from the paper: its MAPE and RMSE are defined in Internet "
        f"Appendix I.4, which we do not have. We compute both on log spreads, "
        f"MAPE = mean |log S_hat - log HJ| / |log HJ| and "
        f"RMSE = sqrt(mean (log S_hat - log HJ)^2), using only months with a "
        f"positive estimate, so our values are not directly comparable to the "
        f"paper's."
    )

    cs = cross_sectional_corr(panel)
    cs.to_csv(out / "fig4_cross_sectional_corr.csv")
    plot_lines(cs * 100, "Cross-sectional correlation with HJ (%)", out / "fig4.pdf")
    wins = (cs.idxmax(axis=1) == "EDGE").mean()
    (out / "fig4_caption.txt").write_text(
        f"Month-by-month cross-sectional Pearson correlation between each "
        f"estimator and HJ, {period}. EDGE has the highest correlation in "
        f"{100 * wins:.0f}% of {len(cs)} months."
    )

    dc = decile_corr(panel)
    dc.to_csv(out / "fig5_size_decile_corr.csv")
    plot_lines(
        dc * 100,
        "Time-series correlation with HJ (%)",
        out / "fig5.pdf",
        xlabel="Size decile (1 = smallest, by last observed market cap)",
    )
    top = (dc.idxmax(axis=1) == "EDGE").sum()
    (out / "fig5_caption.txt").write_text(
        f"Pooled Pearson correlation between each estimator and HJ within size "
        f"deciles, {period}. EDGE has the highest correlation in {top} of "
        f"{len(dc)} deciles."
    )
    write_json(
        out / "summary.json",
        {
            "stock_months": len(panel),
            "permnos": int(panel.permno.nunique()),
            "first_month": str(panel.month.min().date()),
            "last_month": str(panel.month.max().date()),
            "edge_corr_hj": float(panel.edge.corr(panel.hj)),
        },
    )
    print(t3.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
