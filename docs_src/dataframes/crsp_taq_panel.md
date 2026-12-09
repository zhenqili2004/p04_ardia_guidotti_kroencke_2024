# Part C: matched CRSP–TAQ panel

**What it is.** The sample behind Table 3 and Figures 4–5: one row per PERMNO and
calendar month-end with all four baseline estimators and a TAQ benchmark
(`_data/crsp_taq/panel.parquet`).

**Provenance.** `src/merge_crsp_taq.py` (`doit crsp_taq_panel`) takes Part B's
monthly estimates (baseline variant) from October 2003 to the earlier of
`TAQ_BENCHMARK_END` and `CRSP_CORE_END`, inner-joins the HJ benchmark, and keeps
stock-months with a finite `hj` and `common_sample` true. The rows lost at each
step are in `_output/crsp_taq/sample_counts.csv` (columns `step`,
`stock_months`, `dropped`).

**Units.** Spreads are **proportions** (0.01 = 1%); `market_cap` is in dollars.

**Columns.**

| column | meaning |
|---|---|
| `permno`, `month` | stock and calendar month-end |
| `edge`, `ar`, `cs`, `roll` | Part B's final baseline estimates |
| `edge_s2`, `edge_abs` | EDGE's squared-spread moment and its modulus root |
| `common_sample` | always true here |
| `market_cap`, `exchange_code` | the month's market-cap snapshot and exchange |
| `n_hlc`, `n_ohlc` | days usable for high-low-close and for OHLC estimators |
| `hj`, `hj_dw`, `hj_sw`, `qs` | TAQ benchmark spreads (see *Part C: monthly TAQ benchmark spreads*) |
| `n_taq_days`, `n_trades` | matched TAQ days and trades in the month |
