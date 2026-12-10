# Dataframe: `zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_extended` - Part C: Table 3, extended window (every month the panel covers)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T23:25:14+00:00" title="2026-12-09 23:25 UTC">2026-12-09</time></p>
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
$ window         <str> 'extended', 'extended', 'extended', 'extended', 'extended'
$ Estimator      <str> 'EDGE', 'OHLC', 'CHLO', 'OHL', 'CHL'
$ N              <i64> 1023119, 1023119, 1023119, 1023119, 1023119
$ Mean (%)       <f64> 1.2029581095958464, 1.4082217701676234, 1.0214357064909934, 1.5808087501198114, 1.2237667753605077
$ Med (%)        <f64> 0.6266680121508964, 0.6924736905870145, 0.486547504289387, 0.871469414630514, 0.6740499608580226
$ Sd (%)         <f64> 1.95835623313101, 2.4068267528344776, 1.7864042468250734, 2.51838859388036, 1.9408374355921107
$ CorP (%)       <f64> 65.5844459257396, 57.2365317252083, 59.0698425099912, 56.5202650435343, 57.05196288722727
$ CorS (%)       <f64> 53.4728074894743, 47.06436831698883, 38.777625172461164, 46.5224189582701, 39.58888756501525
$ MAPE (%)       <f64> 21.37188660332078, 24.42995212870288, 22.216585384492042, 26.62638504464875, 24.627284783473673
$ RMSE           <f64> 1.6270448186664812, 1.812694428726812, 1.706047746090224, 1.9483940389889831, 1.8625545366053975
$ FNPE (%)       <f64> 30.80198882045979, 33.8687875017471, 38.24999828954403, 32.87027217752774, 35.96326527021783
$ n_valid        <i64> 1023119, 1023119, 1023119, 1023119, 1023119
$ n_log          <i64> 707978, 676601, 631776, 686817, 655172
$ sample_start   <str> '2003-10-31', '2003-10-31', '2003-10-31', '2003-10-31', '2003-10-31'
$ sample_end     <str> '2024-12-31', '2024-12-31', '2024-12-31', '2024-12-31', '2024-12-31'
$ n_stock_months <i64> 1023119, 1023119, 1023119, 1023119, 1023119


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_extended`, of pipeline `zhenqili2004/p04_ardia_guidotti_kroencke_2024`     |
| Where                          | `./_output/crsp_taq/table3_extended.csv`                                                                 |
| Content                        | `sha256:77c1f4bf336a2e1fe8d57590fefc543a492a265708d809eb8af096b73d247368` · 1,976 bytes · 9 rows · 16 columns                                                               |
| Built by                       | `doit` in `zhenqili2004/p04_ardia_guidotti_kroencke_2024`                                 |
| Series                         | 9 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Part C: Table 3, extended window (every month the panel covers)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [crsp_taq_table3_extended](../zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_extended.md)                                       |
| Sources                        | Part C: matched CRSP-TAQ panel                                          |
| Providers                      | This project                                        |
| Tags                           | Part C, Table 3, Edge, Taq                                             |
| How is data pulled?            | Generated by src/analyze_crsp_taq.py (doit crsp_taq_report)                                                   |
| Dataframe Path                 | `./_output/crsp_taq/table3_extended.csv`                                                        |


**Linked Charts:**

- None


## Pipeline Manifest

| Pipeline Name                   | p04_ardia_guidotti_kroencke_2024                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [zhenqili2004/p04_ardia_guidotti_kroencke_2024](../../../index.md)              |
| Maintainer                      | Zhenqi Li               |
| Contributors                    | Zhenqi Li, Jimmy Zhang, Weijie Shen, Brendon Wang |
| Repository                     | https://github.com/zhenqili2004/p04_ardia_guidotti_kroencke_2024                  |
| Pipeline Web Page               | <a href="https://zhenqili2004.github.io/p04_ardia_guidotti_kroencke_2024/">Pipeline Web Page</a> |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_estimator_availability](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_estimator_availability.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_input_coverage](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_input_coverage.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_fig4_corr](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_fig4_corr.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_fig5_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_fig5_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_fig5_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_fig5_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_four_method_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_four_method_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_four_method_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_four_method_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_four_method_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_four_method_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_sample_counts](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_sample_counts.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_cutoffs_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_cutoffs_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_cutoffs_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_cutoffs_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_cutoffs_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_cutoffs_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_diffs_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_diffs_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_diffs_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_diffs_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_diffs_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_diffs_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_a_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_a_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_a_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_a_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_a_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_a_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_b_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_b_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_b_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_b_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_b_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_b_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_c_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_c_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_c_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_c_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_c_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_c_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_d_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_d_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_d_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_d_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_d_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_d_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_e_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_e_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_e_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_e_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_panel_e_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_panel_e_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_sample_counts_extended](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_sample_counts_extended.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_sample_counts_paper_window](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_sample_counts_paper_window.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table4_sample_counts_post_paper](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table4_sample_counts_post_paper.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:extension_criteria_verdicts](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/extension_criteria_verdicts.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_figure2_summary](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_figure2_summary.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_figure3_summary](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_figure3_summary.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_order_splitting_summary](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_order_splitting_summary.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_paper_design_summary](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_paper_design_summary.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_prob_thinning_summary](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_prob_thinning_summary.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_rho_hat_precision_summary](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_rho_hat_precision_summary.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_table2_summary](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_table2_summary.md)<br>  [zhenqili2004/p04_ardia_guidotti_kroencke_2024:taq_benchmark_coverage](../../dataframes/zhenqili2004--p04_ardia_guidotti_kroencke_2024/taq_benchmark_coverage.md)<br>  |


**Build Commands:**
```
doit
```

