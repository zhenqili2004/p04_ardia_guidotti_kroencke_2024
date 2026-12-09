"""Build the monthly HJ effective-spread benchmark keyed to Part B's PERMNOs.

Steps, following the paper's Section 5.1:

1. Attach each TAQ symbol-day's CUSIP from the Daily TAQ master. On days the
   master is missing (whole trading days, notably in 2010), use the nearest
   master date.
2. Match to CRSP: same date, same 8-digit CUSIP, and TAQ symbol root equal to
   the CRSP ticker, using Part B's dated identifier history. Ambiguous matches
   (one symbol to several PERMNOs, or one PERMNO to several symbols on a day)
   are dropped and counted, never resolved by guessing.
3. Each month, winsorize the pooled daily spreads at the 99.5th percentile
   (one-sided) and take each stock's root mean squared spread. That is HJ.

The baseline uses WRDS's trade-weighted average effective spread
(``es_ave``); dollar- and share-weighted versions and the time-weighted quoted
spread are kept as sensitivities. All spreads are proportions (0.01 = 1%).
WRDS's own CRSP-TAQ link is compared with our match as a reconciliation check.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from clean_crsp_daily import save_parquet
from pull_crsp_daily import write_json
from pull_taq import years
from settings import TAQ_BENCHMARK_END, TAQ_BENCHMARK_START, config

WINSOR_QUANTILE = 0.995
MAX_MASTER_GAP_DAYS = 31
SPREADS = {"es_ave": "hj", "es_dw": "hj_dw", "es_sw": "hj_sw", "qs_tw": "qs"}
KEY = ["date", "sym_root", "sym_suffix"]


def month_end(dates):
    """Calendar month-end timestamps, identical to Part B's ``month`` column."""
    return dates.dt.to_period("M").dt.to_timestamp("M")


def normalize_symbols(frame):
    """Missing suffixes become '' so that a plain merge treats them as equal."""
    out = frame.copy()
    out["sym_suffix"] = out["sym_suffix"].fillna("").astype("string")
    out["sym_root"] = out["sym_root"].astype("string")
    return out


def attach_cusip(iid, master, max_gap_days=MAX_MASTER_GAP_DAYS):
    """Add the master CUSIP to each symbol-day; flag symbols with none or several.

    WRDS's master is missing whole trading days (notably in 2010). On a day
    absent from the master, a symbol takes its CUSIP from the nearest master
    date within ``max_gap_days`` (status ``nearest_master_date``). The CRSP
    CUSIP + ticker check in ``match_crsp`` still has to pass afterwards.
    """
    iid, master = normalize_symbols(iid), normalize_symbols(master)
    master = master.dropna(subset=["cusip"]).drop_duplicates(KEY + ["cusip"])
    n_cusips = master.groupby(KEY).cusip.transform("size")
    unique = master.loc[n_cusips.eq(1), KEY + ["cusip"]]
    ambiguous = master.loc[n_cusips.gt(1), KEY].drop_duplicates()
    out = iid.merge(unique, on=KEY, how="left", validate="many_to_one")
    flagged = out.merge(ambiguous.assign(_amb=True), on=KEY, how="left")
    out["cusip_status"] = np.select(
        [flagged["_amb"].eq(True).to_numpy(), out.cusip.isna().to_numpy()],
        ["ambiguous_cusip", "no_master_cusip"],
        "ok",
    )
    gap_day = out.cusip_status.eq("no_master_cusip") & ~out.date.isin(master.date)
    if gap_day.any():
        left = out.loc[gap_day, KEY].reset_index().sort_values("date")
        right = unique.rename(columns={"date": "master_date"}).sort_values(
            "master_date"
        )
        near = pd.merge_asof(
            left,
            right,
            left_on="date",
            right_on="master_date",
            by=["sym_root", "sym_suffix"],
            direction="nearest",
            tolerance=pd.Timedelta(days=max_gap_days),
        ).set_index("index")
        found = near.cusip.dropna()
        out.loc[found.index, "cusip"] = found
        out.loc[found.index, "cusip_status"] = "nearest_master_date"
    return out


def match_crsp(taq, history):
    """Match TAQ symbol-days to PERMNOs on date, CUSIP and symbol root = ticker.

    ``history`` holds Part B's inclusive identifier intervals
    (``permno, valid_from, valid_to, cusip, ticker``).
    Returns the matched rows and a dict of counts for the audit table.
    """
    usable = taq.cusip_status.isin(["ok", "nearest_master_date"])
    t = taq.loc[usable].copy()
    t["cusip8"] = t.cusip.str[:8]
    h = history.dropna(subset=["cusip", "ticker"])[
        ["permno", "valid_from", "valid_to", "cusip", "ticker"]
    ].rename(columns={"cusip": "cusip8", "ticker": "sym_root"})
    h["cusip8"] = h.cusip8.astype("string")
    h["sym_root"] = h.sym_root.astype("string")
    m = t.merge(h, on=["cusip8", "sym_root"], how="inner")
    m = m.loc[m.date.between(m.valid_from, m.valid_to)]
    m = m.drop(columns=["valid_from", "valid_to"]).drop_duplicates(KEY + ["permno"])
    sym_multi = m.groupby(KEY).permno.transform("size").gt(1)
    perm_multi = m.groupby(["permno", "date"]).sym_root.transform("size").gt(1)
    counts = {
        "symbol_days": len(taq),
        "with_unique_cusip": int(usable.sum()),
        "cusip_from_nearest_master_date": int(
            taq.cusip_status.eq("nearest_master_date").sum()
        ),
        "matched_any": len(m.drop_duplicates(KEY)),
        "dropped_symbol_to_many_permnos": int(sym_multi.sum()),
        "dropped_permno_to_many_symbols": int((perm_multi & ~sym_multi).sum()),
    }
    matched = m.loc[~sym_multi & ~perm_multi].copy()
    matched["permno"] = matched.permno.astype("int64")
    counts["matched_unique"] = len(matched)
    return matched, counts


def reconcile_link(matched, link):
    """Share of our matches on which WRDS's taqmclink names the same PERMNO."""
    link = normalize_symbols(link).dropna(subset=["permno"])
    link = link.drop_duplicates(KEY + ["permno"])
    link = link.loc[~link.duplicated(KEY, keep=False)]
    both = matched[KEY + ["permno"]].merge(
        link[KEY + ["permno"]].rename(columns={"permno": "link_permno"}),
        on=KEY,
        how="left",
    )
    in_link = both.link_permno.notna()
    return {
        "our_matches": len(both),
        "in_wrds_link": int(in_link.sum()),
        "same_permno": int((both.permno == both.link_permno).sum()),
    }


def monthly_hj(daily, quantile=WINSOR_QUANTILE):
    """Winsorize each month's pooled daily spreads, then RMS by stock-month.

    Non-finite and negative daily values are treated as missing. Each spread
    column is winsorized and aggregated separately, so a missing dollar-weighted
    value does not remove the baseline.
    """
    d = daily.copy()
    d["month"] = month_end(d.date)
    out = d.groupby(["permno", "month"]).agg(
        n_taq_days=("date", "nunique"), n_trades=("n_trades", "sum")
    )
    for src, name in SPREADS.items():
        x = d[src].where(np.isfinite(d[src]) & d[src].ge(0))
        cap = d.month.map(x.groupby(d.month).quantile(quantile))
        sq = np.minimum(x, cap) ** 2
        g = sq.groupby([d.permno, d.month])
        out[name] = np.sqrt(g.mean())
        out[f"n_{name}_days"] = g.count()
    return out.reset_index()


def main():
    data = Path(config("DATA_DIR"))
    raw, out_dir = data / "taq" / "raw", data / "taq" / "benchmark"
    report = Path(config("OUTPUT_DIR")) / "taq"
    out_dir.mkdir(parents=True, exist_ok=True)
    report.mkdir(parents=True, exist_ok=True)
    history = pd.read_parquet(
        data / "crsp_daily" / "clean" / "identifier_history.parquet"
    )
    audit, recon, daily = [], [], []
    for year in years():
        iid = pd.read_parquet(raw / f"iid_{year}.parquet")
        iid = iid.loc[iid.date.between(TAQ_BENCHMARK_START, TAQ_BENCHMARK_END)]
        taq = attach_cusip(iid, pd.read_parquet(raw / f"master_{year}.parquet"))
        matched, counts = match_crsp(taq, history)
        audit.append({"year": year, **counts})
        link = pd.read_parquet(raw / f"link_{year}.parquet")
        recon.append({"year": year, **reconcile_link(matched, link)})
        daily.append(matched.drop(columns=["cusip_status"]))
        print(year, counts)
    daily = pd.concat(daily, ignore_index=True)
    hj = monthly_hj(daily)
    save_parquet(hj, out_dir / "hj_monthly.parquet")
    pd.DataFrame(audit).to_csv(report / "match_counts.csv", index=False)
    pd.DataFrame(recon).to_csv(report / "link_reconciliation.csv", index=False)
    write_json(
        out_dir / "complete.json",
        {
            "stock_months": len(hj),
            "permnos": int(hj.permno.nunique()),
            "winsor_quantile": WINSOR_QUANTILE,
            "window": [str(TAQ_BENCHMARK_START.date()), str(TAQ_BENCHMARK_END.date())],
        },
    )


if __name__ == "__main__":
    main()
