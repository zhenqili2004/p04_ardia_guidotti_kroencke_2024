# Dataframe: `P04:c_table3_update` - Table 3: estimators vs. the TAQ benchmark, update (after Dec 2021)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T04:09:06+00:00" title="2026-12-10 04:09 UTC">2026-12-10</time></p>
```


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



## DataFrame Glimpse

```text
Rows: 9
Columns: 16
$ window         <str> 'post_paper', 'post_paper', 'post_paper', 'post_paper', 'post_paper'
$ Estimator      <str> 'EDGE', 'OHLC', 'CHLO', 'OHL', 'CHL'
$ N              <i64> 148536, 148536, 148536, 148536, 148536
$ Mean (%)       <f64> 1.183866416914729, 1.440931308489341, 1.0216894127342837, 1.5627299041633207, 1.17109515705958
$ Med (%)        <f64> 0.5967374461649496, 0.673958931517159, 0.4746923571981412, 0.766105973577321, 0.5730892208816986
$ Sd (%)         <f64> 1.748407301965734, 2.24571798234238, 1.6536813416778942, 2.3738956091459564, 1.82903219566673
$ CorP (%)       <f64> 58.80202528970885, 53.06865495171177, 44.85056848739566, 51.328146305030344, 43.53321038789145
$ CorS (%)       <f64> 51.33476662208722, 47.370652558499, 36.0085389493633, 44.1710111107658, 34.94851488103633
$ MAPE (%)       <f64> 22.893080007697762, 26.246660474708182, 24.017282644752083, 28.24464493130019, 26.052373836872416
$ RMSE           <f64> 1.7534523219459277, 1.94533373346124, 1.8535933900146748, 2.074118242692806, 1.9906387904176914
$ FNPE (%)       <f64> 33.8221037324285, 35.808154252167824, 39.6644584477837, 36.417434157376, 39.21944848386923
$ n_valid        <i64> 148536, 148536, 148536, 148536, 148536
$ n_log          <i64> 98298, 95348, 89620, 94443, 90281
$ sample_start   <str> '2022-01-31', '2022-01-31', '2022-01-31', '2022-01-31', '2022-01-31'
$ sample_end     <str> '2024-12-31', '2024-12-31', '2024-12-31', '2024-12-31', '2024-12-31'
$ n_stock_months <i64> 148536, 148536, 148536, 148536, 148536


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `P04:c_table3_update`, of pipeline `P04`     |
| Where                          | `./_output/crsp_taq/table3_post_paper.csv`                                                                 |
| Content                        | `sha256:d1eab9ccf0301a9a7b3f8d10c44ccb3c9276ad841e51e82f82c82f5ab182cd74` · 1,966 bytes · 9 rows · 16 columns                                                               |
| Built by                       | `doit` in `P04`                                 |
| Series                         | 9 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Table 3: estimators vs. the TAQ benchmark, update (after Dec 2021)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [c_table3_update](../P04/c_table3_update.md)                                       |
| Sources                        | Part C: matched CRSP-TAQ panel                                          |
| Providers                      | This project                                        |
| Tags                           | Empirical Results                                             |
| How is data pulled?            | Generated by src/analyze_crsp_taq.py (doit crsp_taq_report)                                                   |
| Dataframe Path                 | `./_output/crsp_taq/table3_post_paper.csv`                                                        |


**Linked Charts:**

- None


## Pipeline Manifest

| Pipeline Name                   | Efficient Estimation of Bid-Ask Spreads from Open, High, Low, and Close Prices                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [P04](../../../index.md)              |
| Maintainer                      | Zhenqi Li               |
| Contributors                    | Zhenqi Li, Jimmy Zhang, Weijie Shen, Brendon Wang |
| Repository                     | https://github.com/zhenqili2004/p04_ardia_guidotti_kroencke_2024                  |
| Pipeline Web Page               | <a href="https://zhenqili2004.github.io/p04_ardia_guidotti_kroencke_2024/">Pipeline Web Page</a> |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [P04:a_figure2](../../dataframes/P04/a_figure2.md)<br>  [P04:a_figure3](../../dataframes/P04/a_figure3.md)<br>  [P04:a_table2](../../dataframes/P04/a_table2.md)<br>  [P04:b_crsp_coverage](../../dataframes/P04/b_crsp_coverage.md)<br>  [P04:b_estimator_availability](../../dataframes/P04/b_estimator_availability.md)<br>  [P04:c_figure4](../../dataframes/P04/c_figure4.md)<br>  [P04:c_figure5_full](../../dataframes/P04/c_figure5_full.md)<br>  [P04:c_figure5_paper](../../dataframes/P04/c_figure5_paper.md)<br>  [P04:c_table3_full](../../dataframes/P04/c_table3_full.md)<br>  [P04:c_table3_paper](../../dataframes/P04/c_table3_paper.md)<br>  [P04:c_table3_sample_counts](../../dataframes/P04/c_table3_sample_counts.md)<br>  [P04:c_table3_update](../../dataframes/P04/c_table3_update.md)<br>  [P04:c_table4_full](../../dataframes/P04/c_table4_full.md)<br>  [P04:c_table4_paper](../../dataframes/P04/c_table4_paper.md)<br>  [P04:c_table4_update](../../dataframes/P04/c_table4_update.md)<br>  [P04:c_taq_coverage](../../dataframes/P04/c_taq_coverage.md)<br>  [P04:x_criteria_verdicts](../../dataframes/P04/x_criteria_verdicts.md)<br>  [P04:x_order_splitting](../../dataframes/P04/x_order_splitting.md)<br>  [P04:x_paper_design](../../dataframes/P04/x_paper_design.md)<br>  [P04:x_prob_thinning](../../dataframes/P04/x_prob_thinning.md)<br>  [P04:x_rho_hat_precision](../../dataframes/P04/x_rho_hat_precision.md)<br>  |


**Build Commands:**
```
doit
```

