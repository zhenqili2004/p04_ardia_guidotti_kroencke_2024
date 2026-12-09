# Part C: Table 3 and the Figure 4–5 correlations

**What it is.** The empirical comparison of the OHLC estimators with the TAQ
benchmark, computed on the shared eight-method subset of the matched CRSP–TAQ panel by `src/analyze_crsp_taq.py`
(`doit crsp_taq_report`), separately for three windows:

| window | months |
|---|---|
| `paper_window` | through `PAPER_SAMPLE_END` (December 2021), the paper's sample end |
| `extended` | every month the panel covers |
| `post_paper` | after `PAPER_SAMPLE_END` only: does the paper's ranking hold out of sample? |

Our panel starts in October 2003 (Daily TAQ only), so the paper window is a subset
of the paper's 1993–2021 sample, and its numbers are not expected to equal the
paper's full-sample Table 3.

**`table3_{window}.csv`.** One row per estimator (EDGE, OHLC, CHLO, OHL, CHL, AR, CS, ROLL) and a final
HJ row (which fills only `N`, the mean, median, sd and `n_valid`).

| column | meaning |
|---|---|
| `window`, `Estimator` | window and estimator |
| `N`, `n_valid`, `n_log`, `n_stock_months` | rows; non-missing estimates; rows with estimate and benchmark both positive (used by the log metrics); stock-months in the window |
| `Mean (%)`, `Med (%)`, `Sd (%)` | the estimate's mean, median and standard deviation, in percent |
| `CorP (%)`, `CorS (%)` | Pearson and Spearman correlation with `hj`, in percent |
| `MAPE (%)` | mean of abs(log estimate − log hj) / abs(log hj), in percent |
| `RMSE` | root mean squared log error against `hj` |
| `FNPE (%)` | share of non-positive estimates, in percent |
| `sample_start`, `sample_end` | first and last month in the window |

**Shared eligibility.** Table 3 and Figures 4–5 require all eight estimates
and HJ to be finite; final zeros remain. The `common_sample_8` flag must agree
with the estimates. This implements the published JFE Table 3/Figure 4 captions
(p. 10), Figure 5 caption (p. 11), and §5.1.

**`table3_four_method_{window}.csv`.** The prior four-method comparison (EDGE,
AR, CS, ROLL, plus HJ) on the broader matched panel, retained for auditing.
It is not the sample used by the current figures. Columns follow Table 3.

**`table3_sample_counts.csv`.** One row per `window`, with
`four_method_stock_months`, `eight_method_stock_months` and
`dropped_for_components` (the difference). These are regenerated counts.

**`table3_diffs_{window}.csv`.** One row per estimator and metric: our value
(`ours`), the paper's printed full-sample value (`paper`, from
`src/simulations/paper_values_empirical.py`), `diff`, and where available a
standard error of the difference (`combined_se`, `diff_se`, with `se_method`:
`mean`, `fisher_z`, `binomial` or `none`).

**`fig4_cross_sectional_corr.csv`.** Indexed by `month` over the eight-method subset:
for each month with at least 30 eligible stocks, EDGE/AR/CS/ROLL correlation with `hj`
across stocks (a fraction, not percent). Figure 4 plots it in percent.

**`fig5_size_decile_corr_{window}.csv`.** Indexed by `size_decile` (1 = smallest):
EDGE/AR/CS/ROLL pooled correlation with `hj` within the decile (a fraction). A
stock's decile uses its final CRSP monthly-size row inside the window, including
months without TAQ matches, and applies to all its eligible months. This is the
same rule as Table 4 Panel C: missing/nonpositive/nonfinite final caps are
excluded without backfill, ties stay together, and empty deciles remain blank.
Cutoffs use only stocks in the eight-method sample. The source is
`DATA_DIR/crsp_daily/clean/monthly_size.parquet`. Figure 5 plots the paper window; `fig5_extended.pdf` the extended one.

A window with no months gives a header-only CSV. `_output/crsp_taq/summary.json`
records each window's stock-months, stocks, first and last month, and EDGE's
correlation with `hj` and `figure5_excluded_for_size` stock-month count; the `*_caption.txt` files are generated from the same
results.
