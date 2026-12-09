# Part B: cleaned CRSP daily prices

**What it is.** The daily input to every monthly spread estimate: one file per
calendar year (`_data/crsp_daily/clean/daily_{year}.parquet`, 1993–2024), one row
per PERMNO and trading day that passes the sample and price checks. April 1993 is
kept only as a lag buffer (`in_core = False`); it never enters reported output.

**Provenance.** `src/pull_crsp_daily.py` (`doit pull:crsp_daily`) extracts WRDS
`crsp.dsf` (daily prices, the legacy CRSP file) and the dated identifier history
`crsp.dsenames` for April 1993 to `CRSP_CORE_END`, with the field names mapped in
`src/crsp_schema.py`. `src/clean_crsp_daily.py` (`doit clean_crsp_daily`) attaches
the history that was valid on each date and applies the filters below. The
decisions behind them are in `CRSP_DATA.md` §2–§3.

**Filters (cumulative).** Historical share code 10 or 11 (common stock) and
exchange code 1, 2 or 3 (NYSE, AMEX, NASDAQ), both from the history valid on the
date; positive, finite high, low and close; low ≤ high; close inside [low, high];
open inside [low, high] when present. A negative CRSP `prc` (a bid/ask midpoint,
not a trade) does not count as a close. `_output/crsp_daily/filter_counts.csv`
reports, by month, the rows and securities left after each stage.

**Units.** Prices are **unadjusted** US dollars; the split factor is applied only
in the monthly step. `market_cap` is in dollars.

**Columns.**

| column | meaning |
|---|---|
| `permno`, `permco` | CRSP security and company identifiers |
| `date`, `month` | trading date; its calendar month-end |
| `open_raw`, `high_raw`, `low_raw`, `close_raw` | CRSP `openprc`, `askhi`, `bidlo`, `prc` as extracted |
| `open`, `high`, `low`, `close` | the same prices where positive and finite (`close` is missing when `prc` was a quote midpoint) |
| `open_nonpositive`, `high_nonpositive`, `low_nonpositive`, `close_nonpositive` | the raw price was zero or negative |
| `price_raw` | signed `prc`, used only for market capitalization |
| `volume`, `shares_thousands`, `shares` | CRSP `vol`; `shrout` in thousands, and in shares |
| `price_factor`, `share_factor` | CRSP `cfacpr`, `cfacshr` |
| `source_valid_from`, `source_valid_to`, `valid_from`, `valid_to` | the identifier interval, as published and clipped to the extraction window |
| `cusip`, `ticker`, `share_code`, `exchange_code` | historical identifiers valid on the date |
| `history_matched`, `common_stock`, `eligible_exchange`, `sample_eligible` | the sample checks (true for every row kept here) |
| `quote_close`, `cap_price_is_quote` | `prc` was negative (a quote midpoint) |
| `missing_hlc`, `missing_open`, `reversed_range`, `close_outside`, `open_outside` | price checks |
| `valid_hlc`, `valid_ohlc` | the row can feed high-low-close estimators; also has a usable open |
| `missing_identifier` | CUSIP or ticker missing |
| `market_cap` | `abs(prc) × shares`, when both are positive and finite |
| `invalid_price_factor` | the split factor is missing, zero or negative |
| `in_core` | the date lies in the analysis window (`CRSP_CORE_START`–`CRSP_CORE_END`) |

**Companion files** in the same folder: `stock_month_coverage.parquet` (per
PERMNO-month day counts `n_raw`, `n_sample`, `n_hlc`, `n_ohlc`,
`n_missing_identifier`, `n_quote_close`, `n_invalid_price_factor`,
`n_price_factors`, including months that fail), `monthly_size.parquet` (the
month's last market-cap snapshot), and `identifier_history.parquet` (the validated
`dsenames` intervals, also used by Part C's TAQ matching).
