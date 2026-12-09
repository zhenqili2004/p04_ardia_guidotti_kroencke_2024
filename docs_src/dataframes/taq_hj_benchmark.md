# Part C: monthly TAQ benchmark spreads (HJ)

**What it is.** The ground truth that Table 3 compares the OHLC estimators with:
one row per PERMNO and calendar month-end, October 2003 to `TAQ_BENCHMARK_END`,
built from intraday trades and quotes (`_data/taq/benchmark/hj_monthly.parquet`).

**Provenance.** `src/pull_taq.py` (`doit pull_taq`) extracts, per year, WRDS Daily
TAQ's intraday indicators (`taqmsec.wrds_iid_{year}`) and its master file
(`taqmsec.mastm_{year}`, symbol to CUSIP). `src/build_taq_benchmark.py`
(`doit taq_benchmark`) matches each TAQ symbol-day to a CRSP PERMNO by date,
8-digit CUSIP and ticker within Part B's dated identifier history, drops ambiguous
matches, and aggregates to months. Our WRDS subscription has Daily TAQ only, so the
benchmark starts in October 2003 (the paper also uses Monthly TAQ for 1993–2003);
see `TAQ_BENCHMARK.md` for the matching rules and their audit files
(`_output/taq/match_counts.csv`, `link_reconciliation.csv`).

**Construction.** Daily values that are negative or not finite are dropped. For
each month, each spread measure is capped at the 99.5th percentile of that month's
daily values pooled across stocks (the paper's winsorization), and the monthly
value is the root mean square of a stock's capped daily values.

**Units.** Spreads are **proportions** (0.01 = 1%), even though the WRDS field
names say "percent".

**Columns.**

| column | meaning |
|---|---|
| `permno`, `month` | stock and calendar month-end |
| `n_taq_days` | matched TAQ trading days in the month |
| `n_trades` | sum of daily trade counts |
| `hj`, `n_hj_days` | trade-weighted effective spread (`effectivespread_percent_ave`, the baseline benchmark) and the days it uses |
| `hj_dw`, `n_hj_dw_days` | dollar-weighted effective spread and its days |
| `hj_sw`, `n_hj_sw_days` | share-weighted effective spread and its days |
| `qs`, `n_qs_days` | time-weighted quoted spread and its days |

`doit taq_validation` checks the benchmark against pre-registered thresholds
(coverage of the CRSP sample, agreement with WRDS's own CRSP–TAQ link where the
link covers a match, effective below quoted spread) and writes
`_output/taq/validation.json`.
