# Dataframe: `P04:x_criteria_verdicts` - Extension: pre-registered criteria and verdicts


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T03:45:31+00:00" title="2026-12-10 03:45 UTC">2026-12-10</time></p>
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
$ value                    <f64> 3.469446951953614e-18, 0.03558271559722792, 0.0366412116486594, 0.0300642017700905, 0.015290335221786577
$ threshold_low            <f64> null, null, null, null, null
$ threshold_high           <f64> 1e-10, 0.1, 0.1, 0.1, 0.1
$ se                       <f64> null, 0.002386899196541313, 0.00213495318920984, 0.001992837043510545, 0.0019408446775055353
$ n_trials                 <i64> 0, 400, 400, 400, 400
$ passed                  <bool> True, True, True, True, True


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `P04:x_criteria_verdicts`, of pipeline `P04`     |
| Where                          | `./_output/extension/criteria_verdicts.parquet`                                                                 |
| Content                        | `sha256:4cf3504132461b5a9a7882302ef879bdb32888d390be3f2f3baaf5aa25ade1ae` · 14,157 bytes · 152 rows · 18 columns                                                               |
| Built by                       | `doit` in `P04`                                 |
| Series                         | 18 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Extension: pre-registered criteria and verdicts                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [x_criteria_verdicts](../P04/x_criteria_verdicts.md)                                       |
| Sources                        | Extension experiment summaries (e1, e1b, e6), bidask reference data (src/estimators/_fixtures/)                                          |
| Providers                      | This project, Emanuele Guidotti (bidask, MIT License)                                        |
| Tags                           | Extension                                             |
| How is data pulled?            | Generated by src/extension/verdicts.py (doit extension_verdicts)                                                   |
| Dataframe Path                 | `./_output/extension/criteria_verdicts.parquet`                                                        |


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

