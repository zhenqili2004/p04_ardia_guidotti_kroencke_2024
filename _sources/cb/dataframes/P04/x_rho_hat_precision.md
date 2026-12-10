# Dataframe: `P04:x_rho_hat_precision` - Extension e6: precision of rho_hat


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T03:45:17+00:00" title="2026-12-10 03:45 UTC">2026-12-10</time></p>
```


**What it is.** One of the four summary tables of the extension's Monte Carlo
experiments (README, section "Extension"). The four tables share these columns;
each holds one experiment:

| dataframe | experiment | design |
|---|---|---|
| `x_order_splitting` | `e1` | trade-sign autocorrelation `rho` x trades per bar (every minute trades) |
| `x_prob_thinning` | `e1b` | minutes without trades (`prob`), under both models of sign persistence |
| `x_rho_hat_precision` | `e6` | sample size x spread / volatility, at `rho = 0.3` |
| `x_paper_design` | `e1p` | the paper's design (one month of 21 daily bars), descriptive only |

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
Rows: 160
Columns: 45
$ experiment                        <str> 'e6', 'e6', 'e6', 'e6', 'e6'
$ cell                              <i64> 0, 0, 0, 0, 0
$ n_bars                            <i64> 250, 250, 250, 250, 250
$ trades                            <i64> 390, 390, 390, 390, 390
$ prob                              <f64> 1.0, 1.0, 1.0, 1.0, 1.0
$ trades_per_bar_expected           <f64> 390.0, 390.0, 390.0, 390.0, 390.0
$ spread                            <f64> 0.01, 0.01, 0.01, 0.01, 0.01
$ spread_to_volatility              <f64> 0.1, 0.1, 0.1, 0.1, 0.1
$ volatility                        <f64> 0.1, 0.1, 0.1, 0.1, 0.1
$ overnight                         <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ rho                               <f64> 0.3, 0.3, 0.3, 0.3, 0.3
$ persistence                       <str> 'time', 'time', 'time', 'time', 'time'
$ alpha                             <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ impact                            <str> 'surprise', 'surprise', 'surprise', 'surprise', 'surprise'
$ auction_open                     <bool> False, False, False, False, False
$ auction_close                    <bool> False, False, False, False, False
$ tick                              <f64> null, null, null, null, null
$ prediction                        <str> 'order_splitting', 'order_splitting', 'order_splitting', 'order_splitting', 'order_splitting'
$ n_trials                          <i64> 400, 400, 400, 400, 400
$ rho_b_realized_mean               <f64> 0.300140562248996, 0.300140562248996, 0.300140562248996, 0.300140562248996, 0.300140562248996
$ rho_b_expected_mean               <f64> 0.3, 0.3, 0.3, 0.3, 0.3
$ boundary_gap_mean_mean            <f64> 1.0, 1.0, 1.0, 1.0, 1.0
$ effective_spread_mean             <f64> 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999
$ effective_spread_open_close_mean  <f64> 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999
$ trades_per_bar_mean               <f64> 390.0, 390.0, 390.0, 390.0, 390.0
$ estimator                         <str> 'EDGE', 'OHL', 'OHLC', 'CHL', 'CHLO'
$ n_valid                           <i64> 400, 400, 400, 400, 400
$ mean                              <f64> 0.007577717543399216, 0.013715877321141452, 0.00796536391513801, 0.0136550059737356, 0.00729012493973696
$ median                            <f64> 0.00845963904622284, 0.010698365695785488, 0.009021446423567005, 0.011144242134123983, 0.007865844396915685
$ bias_open_close                   <f64> -0.002422282456600682, 0.003715877321141554, -0.0020346360848618864, 0.0036550059737357034, -0.0027098750602629383
$ rmse_open_close                   <f64> 0.00530550084646993, 0.014739805396394773, 0.00580444020635824, 0.014667430157577722, 0.006268599676271144
$ bias_all                          <f64> -0.002422282456600682, 0.0037158773211415546, -0.0020346360848618864, 0.0036550059737357034, -0.0027098750602629383
$ rmse_all                          <f64> 0.00530550084646993, 0.014739805396394773, 0.00580444020635824, 0.01466743015757772, 0.006268599676271144
$ fnpe                              <f64> 0.1725, 0.44, 0.225, 0.4425, 0.275
$ mean_s2                           <f64> 7.27874724682257e-05, null, null, null, null
$ se_s2                             <f64> 3.97342580142506e-06, null, null, null, null
$ mean_predicted_s2                 <f64> 7.02850734394187e-05, null, null, null, null
$ mean_w2                           <f64> 0.9899585759909467, null, null, null, null
$ median_bias                       <f64> null, null, null, null, null
$ sd                                <f64> 0.004726174854385232, 0.01428159756225261, 0.00544296304674085, 0.014222522248432047, 0.00565968188653333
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
| What                           | Dataframe `P04:x_rho_hat_precision`, of pipeline `P04`     |
| Where                          | `./_output/extension/e6_precision.parquet`                                                                 |
| Content                        | `sha256:df17d7c0c0dbf220520d3be42c84166f2700cf1a991a71f792de0dd0e8d9d4c6` · 38,301 bytes · 160 rows · 45 columns                                                               |
| Built by                       | `doit` in `P04`                                 |
| Series                         | 45 columns documented                                             |



**Used by:** `P04:chart/ext_reliability_precision`



## Dataframe Manifest

| Dataframe Name                 | Extension e6: precision of rho_hat                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [x_rho_hat_precision](../P04/x_rho_hat_precision.md)                                       |
| Sources                        | Simulation: simulate_ohlc_violations (src/simulations/violations.py)                                          |
| Providers                      | This project                                        |
| Tags                           | Extension                                             |
| How is data pulled?            | Generated by src/extension/experiments.py (doit extension_experiments:e6)                                                   |
| Dataframe Path                 | `./_output/extension/e6_precision.parquet`                                                        |


**Linked Charts:**


- [P04:chart/ext_reliability_precision](../../charts/P04.ext_reliability_precision.md)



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

