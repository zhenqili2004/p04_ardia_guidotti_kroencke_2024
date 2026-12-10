# Dataframe: `P04:x_paper_design` - Extension e1p: the paper's simulation design


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T03:45:29+00:00" title="2026-12-10 03:45 UTC">2026-12-10</time></p>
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
Rows: 1260
Columns: 45
$ experiment                        <str> 'e1p', 'e1p', 'e1p', 'e1p', 'e1p'
$ cell                              <i64> 0, 0, 0, 0, 0
$ n_bars                            <i64> 21, 21, 21, 21, 21
$ trades                            <i64> 2, 2, 2, 2, 2
$ prob                              <f64> 1.0, 1.0, 1.0, 1.0, 1.0
$ trades_per_bar_expected           <f64> 2.0, 2.0, 2.0, 2.0, 2.0
$ spread                            <f64> 0.01, 0.01, 0.01, 0.01, 0.01
$ spread_to_volatility              <f64> 0.33333333333333337, 0.33333333333333337, 0.33333333333333337, 0.33333333333333337, 0.33333333333333337
$ volatility                        <f64> 0.03, 0.03, 0.03, 0.03, 0.03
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
$ rho_b_realized_mean               <f64> -0.012, -0.012, -0.012, -0.012, -0.012
$ rho_b_expected_mean               <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ boundary_gap_mean_mean            <f64> 1.0, 1.0, 1.0, 1.0, 1.0
$ effective_spread_mean             <f64> 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999
$ effective_spread_open_close_mean  <f64> 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999, 0.0099999999999999
$ trades_per_bar_mean               <f64> 2.0, 2.0, 2.0, 2.0, 2.0
$ estimator                         <str> 'EDGE', 'OHL', 'OHLC', 'CHL', 'CHLO'
$ n_valid                           <i64> 400, 400, 400, 400, 400
$ mean                              <f64> 0.0096011636409377, 0.010602077980856718, 0.009292236851883495, 0.012282726782607532, 0.010892372149146129
$ median                            <f64> 0.010233141123394508, 0.010188524100530475, 0.007281305522283394, 0.012559446123378677, 0.010684500290949448
$ bias_open_close                   <f64> -0.000398836359062197, 0.00060207798085682, -0.0007077631481164036, 0.0022827267826076316, 0.0008923721491462303
$ rmse_open_close                   <f64> 0.00887825758883649, 0.010487797176259653, 0.00988323366027976, 0.011418225318188813, 0.010700456056409095
$ bias_all                          <f64> -0.000398836359062197, 0.00060207798085682, -0.0007077631481164036, 0.0022827267826076316, 0.0008923721491462304
$ rmse_all                          <f64> 0.00887825758883649, 0.010487797176259653, 0.00988323366027976, 0.011418225318188813, 0.010700456056409095
$ fnpe                              <f64> 0.375, 0.4125, 0.435, 0.35, 0.395
$ mean_s2                           <f64> 9.193639325678224e-05, null, null, null, null
$ se_s2                             <f64> 1.5086944513370023e-05, null, null, null, null
$ mean_predicted_s2                 <f64> 0.00010068099044528773, null, null, null, null
$ mean_w2                           <f64> 0.586460457763193, null, null, null, null
$ median_bias                       <f64> null, null, null, null, null
$ sd                                <f64> 0.00888040208692638, 0.010483613742793923, 0.00987020421460216, 0.011201728646265056, 0.010676535148141176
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
| What                           | Dataframe `P04:x_paper_design`, of pipeline `P04`     |
| Where                          | `./_output/extension/e1p_paper_design.parquet`                                                                 |
| Content                        | `sha256:927a2805d9fcde326a5ad1e7b8d6693073a47c79907cc415b19e5f1ba8605b53` · 118,432 bytes · 1,260 rows · 45 columns                                                               |
| Built by                       | `doit` in `P04`                                 |
| Series                         | 45 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Extension e1p: the paper's simulation design                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [x_paper_design](../P04/x_paper_design.md)                                       |
| Sources                        | Simulation: simulate_ohlc_violations (src/simulations/violations.py)                                          |
| Providers                      | This project                                        |
| Tags                           | Extension                                             |
| How is data pulled?            | Generated by src/extension/experiments.py (doit extension_experiments:e1p)                                                   |
| Dataframe Path                 | `./_output/extension/e1p_paper_design.parquet`                                                        |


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

