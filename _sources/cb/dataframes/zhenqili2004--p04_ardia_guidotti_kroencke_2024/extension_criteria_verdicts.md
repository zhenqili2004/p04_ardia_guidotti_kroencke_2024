# Dataframe: `zhenqili2004/p04_ardia_guidotti_kroencke_2024:extension_criteria_verdicts` - Extension: pre-registered criteria and verdicts


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T23:30:52+00:00" title="2026-12-09 23:30 UTC">2026-12-09</time></p>
```


**What it is.** The extension's pre-registered success criteria, scored. The
thresholds were committed in `src/extension/criteria.py` before the formal runs.
A criterion that is not met is a result, reported here, not an error.

**Provenance.** `src/extension/verdicts.py` reads the summaries of the scored
experiments (`e1`, `e1b`, `e6`; the paper's design `e1p` is descriptive only),
keeps the cells inside the pre-registered applicable region, and compares each
cell's statistic with its bounds. It also compares this repository's EDGE with
the author's `bidask` package on the author's reference data. Built by
`doit extension_verdicts`.

**Grain.** One row per criterion x scored cell (one row for the `bidask`
comparison). The price-impact and opening-auction predictions in `criteria.py`
belong to Priority 2: no Priority 1 cell has price impact or an auction, so
they have no rows until those experiments are run.

**Columns.**

| column | meaning |
|---|---|
| `criterion` | `edge_vs_bidask`, `prediction_order_splitting`, `rho_hat_median_bias` or `rho_hat_coverage` |
| `priority` | priority of the agreed extension the criterion belongs to |
| `experiment`, `cell` | where the statistic comes from (`reference` for the `bidask` comparison) |
| `n_bars`, `trades`, `prob`, `trades_per_bar_expected`, `spread_to_volatility`, `rho`, `persistence` | the cell's design (see the experiment summaries) |
| `statistic` | what `value` measures, in words |
| `value` | the statistic in this cell |
| `threshold_low`, `threshold_high` | the pre-registered bounds (NaN where there is none) |
| `se` | standard error of `value`, where one is defined |
| `n_trials` | simulated samples behind `value` |
| `passed` | whether `value` lies within the bounds |



## DataFrame Glimpse

```text
Rows: 152
Columns: 18
$ criterion                <str> 'edge_vs_bidask', 'prediction_order_splitting', 'prediction_order_splitting', 'prediction_order_splitting', 'prediction_order_splitting'
$ priority                 <i64> 1, 1, 1, 1, 1
$ experiment               <str> 'reference', 'e1', 'e1', 'e1', 'e1'
$ cell                     <i64> -1, 3, 4, 5, 6
$ n_bars                   <f64> null, 2000.0, 2000.0, 2000.0, 2000.0
$ trades                   <f64> null, 20.0, 50.0, 100.0, 390.0
$ prob                     <f64> null, 1.0, 1.0, 1.0, 1.0
$ trades_per_bar_expected  <f64> null, 20.0, 50.0, 100.0, 390.0
$ spread_to_volatility     <f64> null, 0.67, 0.67, 0.67, 0.67
$ rho                      <f64> null, 0.0, 0.0, 0.0, 0.0
$ persistence              <str> null, 'time', 'time', 'time', 'time'
$ statistic                <str> 'max |edge - bidask.edge| on the reference data', '|mean S_hat^2 / mean predicted S^2 - 1|', '|mean S_hat^2 / mean predicted S^2 - 1|', '|mean S_hat^2 / mean predicted S^2 - 1|', '|mean S_hat^2 / mean predicted S^2 - 1|'
$ value                    <f64> 3.469446951953614e-18, 0.03558271559722792, 0.03664121164865963, 0.0300642017700905, 0.015290335221786577
$ threshold_low            <f64> null, null, null, null, null
$ threshold_high           <f64> 1e-10, 0.1, 0.1, 0.1, 0.1
$ se                       <f64> null, 0.0023868991965413132, 0.00213495318920984, 0.001992837043510545, 0.0019408446775055347
$ n_trials                 <i64> 0, 400, 400, 400, 400
$ passed                  <bool> True, True, True, True, True


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `zhenqili2004/p04_ardia_guidotti_kroencke_2024:extension_criteria_verdicts`, of pipeline `zhenqili2004/p04_ardia_guidotti_kroencke_2024`     |
| Where                          | `./_output/extension/criteria_verdicts.parquet`                                                                 |
| Content                        | `sha256:959e0440ffc4a37b5b36373d0ec1e4e9e6c498e393020799363dc04e073a6dcf` · 14,157 bytes · 152 rows · 18 columns                                                               |
| Built by                       | `doit` in `zhenqili2004/p04_ardia_guidotti_kroencke_2024`                                 |
| Series                         | 18 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Extension: pre-registered criteria and verdicts                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [extension_criteria_verdicts](../zhenqili2004--p04_ardia_guidotti_kroencke_2024/extension_criteria_verdicts.md)                                       |
| Sources                        | Extension experiment summaries (e1, e1b, e6), bidask reference data (src/estimators/_fixtures/)                                          |
| Providers                      | This project, Emanuele Guidotti (bidask, MIT License)                                        |
| Tags                           | Extension, Simulation, Pre-Registration, Validation                                             |
| How is data pulled?            | Generated by src/extension/verdicts.py (doit extension_verdicts)                                                   |
| Dataframe Path                 | `./_output/extension/criteria_verdicts.parquet`                                                        |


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

