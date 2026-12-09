# Part B: monthly spread estimates from CRSP daily prices

**What it is.** The project's main cleaned dataset: one row per PERMNO and calendar
month-end, May 1993 to `CRSP_CORE_END`, for every month with at least one
sample-eligible day, including months where an estimator fails
(`_data/crsp_daily/monthly/estimates_{year}.parquet`). A missing estimate is a
failure and is never replaced by zero; zero is a valid estimate.

**Provenance.** `src/estimate_crsp_monthly.py` (`doit crsp_monthly`) reads the
cleaned daily files (see *Part B: cleaned CRSP daily prices*), divides prices by
the CRSP split factor, and computes all eight of the paper's estimators per
stock-month with `src/estimators/monthly_batch.py`, which matches the scalar
estimators in `src/estimators/` and, on a fixed sample, the authors' R functions
(`CRSP_MONTHLY.md`). `doit validate_crsp_monthly` checks the saved panel (keys,
every configured month present, status and availability agreement) and writes
`_output/crsp_monthly/validation.json`.

**Units.** Spreads are **proportions** (0.01 = 1% = 100 bp). `*_s2` columns are
squared-spread moments (proportion², can be negative). The final estimate of
every method applies the paper's Eq. 26: negative squared spreads become zero.

**Variants.** Every estimator block appears four times, with a column prefix:

| prefix | price adjustment | which observations a monthly estimate uses |
|---|---|---|
| (none) | divided by `cfacpr` | only the month's own days (the replication baseline) |
| `raw_` | none | only the month's own days |
| `boundary_` | divided by `cfacpr` | moments may use the previous month's last days |
| `gap_` | divided by `cfacpr` | only pairs of adjacent trading sessions |

**Columns** (shown for the baseline; repeat with each prefix).

| column | meaning |
|---|---|
| `permno`, `month` | stock and calendar month-end |
| `n_raw`, `n_sample`, `n_hlc`, `n_ohlc`, `n_missing_identifier`, `n_quote_close`, `n_invalid_price_factor`, `n_price_factors` | day counts from the coverage file |
| `first_date`, `last_date`, `n_cusips`, `n_tickers`, `exchange_code` | the month's retained days and identifiers |
| `n_prior_rows`, `n_invalid_factors`, `boundary_invalid_factor`, `n_within_month_gaps`, `missing_sessions_between_rows`, `boundary_gap_sessions` | lag and gap diagnostics used by the variants |
| `edge`, `ar`, `cs`, `roll` | final estimates of EDGE, Abdi–Ranaldo, Corwin–Schultz and Roll |
| `ohl`, `chl`, `ohlc`, `chlo` | final estimates of EDGE's four building blocks |
| `{method}_status` | `ok`, or why the estimate is missing (`insufficient_informative_periods`, `degenerate_prices`, `missing_open`, `insufficient_pairs`, `nonfinite_moments`, `invalid_price_factor`, `no_clean_rows`) |
| `{method}_negative` | the squared-spread estimate was negative before Eq. 26 |
| `edge_s2`, `ar_s2`, `roll_s2`, `ohl_s2`, `chl_s2`, `ohlc_s2`, `chlo_s2` | squared-spread moments before truncation |
| `edge_signed`, `ohl_signed`, `chl_signed`, `ohlc_signed`, `chlo_signed`, `cs_signed` | signed root `sign(x)·sqrt(abs(x))`; for CS, the signed spread itself |
| `edge_abs` | `sqrt(abs(edge_s2))`, the modulus alternative to Eq. 26 |
| `edge_informative_periods`, `roll_pairs`, `ar_pairs`, `cs_pairs`, `{component}_pairs` | observations each estimate used |
| `common_sample` | all four of EDGE, AR, CS and Roll are available (the Table 3 sample) |
| `common_sample_8` | all eight estimators are available |
| `permco`, `cap_date`, `market_cap`, `price_raw`, `shares`, `cap_price_is_quote`, `cusip`, `ticker` | the month's last market-cap snapshot |
| `size_available` | `market_cap` is positive and finite |

`_output/crsp_monthly/summary.json`, `estimator_coverage.csv` and
`failure_reasons.csv` summarize availability and failures by variant and method;
`sensitivity_comparison.csv` compares each variant with the baseline.
