# Dataframe: `zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_four_method_paper_window` - Part C: historical four-method Table 3 comparison, paper_window


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T23:25:09+00:00" title="2026-12-09 23:25 UTC">2026-12-09</time></p>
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
Rows: 5
Columns: 16
$ window         <str> 'paper_window', 'paper_window', 'paper_window', 'paper_window', 'paper_window'
$ Estimator      <str> 'EDGE', 'AR', 'CS', 'ROLL', 'HJ'
$ N              <i64> 874583, 874583, 874583, 874583, 874583
$ Mean (%)       <f64> 1.20620057333466, 1.156431854171785, 0.507124644510302, 1.7959143826436426, 0.867373096412708
$ Med (%)        <f64> 0.630860133413741, 0.6572458987015225, 0.26057319365632864, 1.0714928561441053, 0.22358243148905424
$ Sd (%)         <f64> 1.9917987594061664, 1.7658495363147582, 0.76724589982974, 2.7287035281309935, 1.6404910342880563
$ CorP (%)       <f64> 66.76412450824604, 55.8126688506953, 35.173116390507374, 42.5526090141458, null
$ CorS (%)       <f64> 53.8856856099153, 41.42606725595685, 33.55210567580975, 28.1864405012955, null
$ MAPE (%)       <f64> 21.126626353249517, 24.513750572094033, 26.22346058005497, 31.109342010400574, null
$ RMSE           <f64> 1.6057330103936058, 1.8184828825049189, 2.3914228942924063, 2.3084821342613684, null
$ FNPE (%)       <f64> 30.28906347367831, 36.1709523281381, 27.23343582027092, 34.904177190729754, null
$ n_valid        <i64> 874583, 874583, 874583, 874583, 874583
$ n_log          <i64> 609680, 558238, 636404, 569317, null
$ sample_start   <str> '2003-10-31', '2003-10-31', '2003-10-31', '2003-10-31', '2003-10-31'
$ sample_end     <str> '2021-12-31', '2021-12-31', '2021-12-31', '2021-12-31', '2021-12-31'
$ n_stock_months <i64> 874583, 874583, 874583, 874583, 874583


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `zhenqili2004/p04_ardia_guidotti_kroencke_2024:crsp_taq_table3_four_method_paper_window`, of pipeline `zhenqili2004/p04_ardia_guidotti_kroencke_2024`     |
| Where                          | `./_output/crsp_taq/table3_four_method_paper_window.csv`                                                                 |
| Content                        | `sha256:fad0975f010a181369b80f381041382850bc24e552d6149d552f2bb3add5afe7` · 1,124 bytes · 5 rows · 16 columns                                                               |
| Built by                       | `doit` in `zhenqili2004/p04_ardia_guidotti_kroencke_2024`                                 |
| Series                         | 9 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Part C: historical four-method Table 3 comparison, paper_window                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [crsp_taq_table3_four_method_paper_window](../zhenqili2004--p04_ardia_guidotti_kroencke_2024/crsp_taq_table3_four_method_paper_window.md)                                       |
| Sources                        | Part C: matched CRSP-TAQ panel                                          |
| Providers                      | This project                                        |
| Tags                           | Part C, Table 3, Sample Audit                                             |
| How is data pulled?            | Generated by src/analyze_crsp_taq.py (doit crsp_taq_report)                                                   |
| Dataframe Path                 | `./_output/crsp_taq/table3_four_method_paper_window.csv`                                                        |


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

