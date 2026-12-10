# Dataframe: `zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_prob_thinning_summary` - Extension e1b: minutes without trades


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T23:29:16+00:00" title="2026-12-09 23:29 UTC">2026-12-09</time></p>
```


**What it is.** One of the four summary tables of the extension's Monte Carlo
experiments (README, section "Extension"). The four tables share these columns;
each holds one experiment:

| dataframe | experiment | design |
|---|---|---|
| `sim_order_splitting_summary` | `e1` | trade-sign autocorrelation `rho` x trades per bar (every minute trades) |
| `sim_prob_thinning_summary` | `e1b` | minutes without trades (`prob`), under both models of sign persistence |
| `sim_rho_hat_precision_summary` | `e6` | sample size x spread / volatility, at `rho = 0.3` |
| `sim_paper_design_summary` | `e1p` | the paper's design (one month of 21 daily bars), descriptive only |

**Provenance.** No external data. Prices are simulated by
`simulate_ohlc_violations` (`src/simulations/violations.py`), which extends the
paper's simulation (`src/simulations/simulator.py`, a port of the author's R
`sim()`) with autocorrelated trade signs. `src/extension/experiments.py` runs
every cell of an experiment 400 times with committed seeds, scores each sample
with every estimator (`src/estimators/`, `src/extension/diagnostics.py`), and
writes this summary and a per-trial table (`<stem>_trials.parquet`). Built by
`doit extension_experiments`. Two runs of the same commit give the same table.

**Grain.** One row per design cell x estimator. Spread estimators follow the
paper's conventions: a negative squared-spread estimate is set to zero only at
the final estimate (Eq. 26), and the fraction of non-positive estimates is
counted before that reset.

**Columns.**

| column | meaning |
|---|---|
| `experiment`, `cell` | experiment key and the index of the design cell in it |
| `n_bars` | bars in each simulated sample |
| `trades` | one-minute slots per bar |
| `prob` | probability that a slot has a trade |
| `trades_per_bar_expected` | `trades * prob` |
| `spread` | true spread `S` (proportional: 0.01 = 1%) |
| `spread_to_volatility` | `S` over the per-bar volatility of the efficient price |
| `volatility` | per-bar volatility of the efficient price |
| `overnight` | volatility of the close-to-open return (0 here) |
| `rho` | trade-sign autocorrelation: a trade keeps the previous sign with probability `(1 + rho) / 2` |
| `persistence` | `time`: persistence decays through minutes without a trade; `trade`: it passes from trade to trade |
| `alpha`, `impact` | permanent price impact and its model (none in these experiments) |
| `auction_open`, `auction_close`, `tick` | auction prints and price grid (none here; `tick` NaN) |
| `prediction` | which analytical prediction applies to the cell (`order_splitting` here) |
| `n_trials` | simulated samples in the cell |
| `rho_b_realized_mean` | mean realized sign correlation of the two trades at a bar boundary (the truth for `rho_hat`) |
| `rho_b_expected_mean` | the boundary correlation the design implies |
| `boundary_gap_mean_mean` | mean number of slots between the two boundary trades |
| `effective_spread_mean` | root mean square effective spread of all trades (paper's Eq. 1) |
| `effective_spread_open_close_mean` | the same over the open and close trades only: what EDGE targets |
| `trades_per_bar_mean` | realized trades per bar |
| `estimator` | `EDGE`, its building blocks `OHL`, `OHLC`, `CHL`, `CHLO`, `AR`, `CS`, `Roll`, `spread_x1` (`sqrt(max(mean x1, 0))`), or `rho_hat` |
| `n_valid` | samples with a defined estimate |
| `mean`, `median`, `sd` | across samples (spread estimators after the reset to zero) |
| `bias_open_close`, `rmse_open_close` | error against `effective_spread_open_close` |
| `bias_all`, `rmse_all` | error against `effective_spread` |
| `fnpe` | share of non-positive estimates, before the reset |
| `mean_s2`, `se_s2` | EDGE row: mean signed squared spread and its standard error |
| `mean_predicted_s2` | EDGE row: mean predicted squared spread `S^2 (1 - w2 rho_b)` |
| `mean_w2` | EDGE row: mean weight of EDGE on the moment `x2` |
| `median_bias` | `rho_hat` row: median of `rho_hat - rho_b` (realized) |
| `coverage` | `rho_hat` row: share of samples whose 95% interval covers the realized `rho_b` |
| `reject_rate` | `rho_hat` row: share of samples in which the z-test of `E[x1] = E[x2]` rejects at 5% |
| `reliable_rate` | `rho_hat` row: share of samples that `edge_diagnostics` flags as reliable |
| `mean_se`, `coverage_expected` | `rho_hat` row, supplementary: mean standard error, and coverage of the design's `rho_b`. Added after the first runs; not used by the verdicts |

Columns that do not apply to an estimator are empty (NaN).



## DataFrame Glimpse

```text
Rows: 120
Columns: 45
$ experiment                        <str> 'e1b', 'e1b', 'e1b', 'e1b', 'e1b'
$ cell                              <i64> 0, 0, 0, 0, 0
$ n_bars                            <i64> 2000, 2000, 2000, 2000, 2000
$ trades                            <i64> 390, 390, 390, 390, 390
$ prob                              <f64> 0.05, 0.05, 0.05, 0.05, 0.05
$ trades_per_bar_expected           <f64> 19.5, 19.5, 19.5, 19.5, 19.5
$ spread                            <f64> 0.01, 0.01, 0.01, 0.01, 0.01
$ spread_to_volatility              <f64> 0.67, 0.67, 0.67, 0.67, 0.67
$ volatility                        <f64> 0.014925373134328358, 0.014925373134328358, 0.014925373134328358, 0.014925373134328358, 0.014925373134328358
$ overnight                         <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ rho                               <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ persistence                       <str> 'time', 'time', 'time', 'time', 'time'
$ alpha                             <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ impact                            <str> 'surprise', 'surprise', 'surprise', 'surprise', 'surprise'
$ auction_open                     <bool> False, False, False, False, False
$ auction_close                    <bool> False, False, False, False, False
$ tick                              <f64> null, null, null, null, null
$ prediction                        <str> 'order_splitting', 'order_splitting', 'order_splitting', 'order_splitting', 'order_splitting'
$ n_trials                          <i64> 400, 400, 400, 400, 400
$ rho_b_realized_mean               <f64> 0.0014207103551775885, 0.0014207103551775885, 0.0014207103551775885, 0.0014207103551775885, 0.0014207103551775885
$ rho_b_expected_mean               <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ boundary_gap_mean_mean            <f64> 38.97659954977488, 38.97659954977488, 38.97659954977488, 38.97659954977488, 38.97659954977488
$ effective_spread_mean             <f64> 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999
$ effective_spread_open_close_mean  <f64> 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999
$ trades_per_bar_mean               <f64> 19.50019375, 19.50019375, 19.50019375, 19.50019375, 19.50019375
$ estimator                         <str> 'EDGE', 'OHL', 'OHLC', 'CHL', 'CHLO'
$ n_valid                           <i64> 400, 400, 400, 400, 400
$ mean                              <f64> 0.010191688853842935, 0.010186627063634124, 0.010164874152894028, 0.010220911525916443, 0.010200281098147228
$ median                            <f64> 0.010204754628895939, 0.010182246770321233, 0.010163063741642563, 0.010247706821034708, 0.01021584895391973
$ bias_open_close                   <f64> 0.00019168885384303629, 0.00018662706363422522, 0.00016487415289413062, 0.00022091152591654476, 0.00020028109814733048
$ rmse_open_close                   <f64> 0.0003177116979224992, 0.0005094966767545504, 0.00040347768992252884, 0.0005288042931924003, 0.0004017604255910274
$ bias_all                          <f64> 0.0001916888538430362, 0.0001866270636342252, 0.00016487415289413054, 0.00022091152591654467, 0.0002002810981473304
$ rmse_all                          <f64> 0.000317711697922499, 0.0005094966767545504, 0.00040347768992252884, 0.0005288042931924, 0.0004017604255910273
$ fnpe                              <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ mean_s2                           <f64> 0.00010393471779985543, null, null, null, null
$ se_s2                             <f64> 2.5774103937285844e-07, null, null, null, null
$ mean_predicted_s2                 <f64> 9.98977934564214e-05, null, null, null, null
$ mean_w2                           <f64> 0.6714735777701365, null, null, null, null
$ median_bias                       <f64> null, null, null, null, null
$ sd                                <f64> 0.0002536868124403706, 0.000474679369683585, 0.0003687148445127662, 0.0004810515614024728, 0.00034871611465134
$ coverage                          <f64> null, null, null, null, null
$ reject_rate                       <f64> null, null, null, null, null
$ reliable_rate                     <f64> null, null, null, null, null
$ mean_se                           <f64> null, null, null, null, null
$ coverage_expected                 <f64> null, null, null, null, null


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_prob_thinning_summary`, of pipeline `zhenqili2004/p04_ardia_guidotti_kroencke_2024`     |
| Where                          | `./_output/extension/e1b_prob_thinning.parquet`                                                                 |
| Content                        | `sha256:ba76e91a2b6a152c384c50773879cf5ee37f228d4ed41235335d058330010b0d` · 35,484 bytes · 120 rows · 45 columns                                                               |
| Built by                       | `doit` in `zhenqili2004/p04_ardia_guidotti_kroencke_2024`                                 |
| Series                         | 45 columns documented                                             |



**Used by:** `zhenqili2004/p04_ardia_guidotti_kroencke_2024:chart/ext_prob_thinning`



## Dataframe Manifest

| Dataframe Name                 | Extension e1b: minutes without trades                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [sim_prob_thinning_summary](../zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_prob_thinning_summary.md)                                       |
| Sources                        | Simulation: simulate_ohlc_violations (src/simulations/violations.py)                                          |
| Providers                      | This project                                        |
| Tags                           | Extension, Simulation, Trading Frequency, Rho_Hat                                             |
| How is data pulled?            | Generated by src/extension/experiments.py (doit extension_experiments:e1b)                                                   |
| Dataframe Path                 | `./_output/extension/e1b_prob_thinning.parquet`                                                        |


**Linked Charts:**


- [zhenqili2004/p04_ardia_guidotti_kroencke_2024:chart/ext_prob_thinning](../../charts/zhenqili2004--p04_ardia_guidotti_kroencke_2024.ext_prob_thinning.md)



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

