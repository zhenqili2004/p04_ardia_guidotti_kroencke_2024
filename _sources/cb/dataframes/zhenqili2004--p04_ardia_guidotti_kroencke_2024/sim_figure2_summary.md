# Dataframe: `zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_figure2_summary` - Figure 2: estimated spread of four estimators vs. trading frequency (single-series)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T23:27:35+00:00" title="2026-12-09 23:27 UTC">2026-12-09</time></p>
```


**What it is.** The Part A reproduction of Ardia, Guidotti & Kroencke (2024),
Figure 2 (text p. 6; figure p. 7): the estimated spread of four estimators
(EDGE, AR, CS, and Roll as an explicit extra comparison) as a function of
trading frequency, under the paper's single-series design. One row per
(frequency, estimator); every point on the paper's four curves comes from
the `estimate` column of this frame.

**Single-series design.** The paper's Figure 2 applies each estimator
**once** to a whole 210,000-day series (10,000 months × 21 days) at each
frequency. This is not interchangeable with the finite-sample "average of
many short-sample trials" design used by `src/simulations/monte_carlo.py`:
EDGE's efficient weighting and Eq. 26 final-truncation convention are
nonlinear, so averaging estimates from short samples does not converge to
the same number as one estimate from the pooled sample. This frame
honours the paper's single-series design; `_output/simulations/mc_*`
files are the course's finite-sample experiment.

**Provenance.** No external data. Prices are simulated by
`simulate_ohlc` (`src/simulations/simulator.py`). For each frequency,
`src/simulations/figure2.py` draws one `n_bars`-day series with
`TICKS_PER_DAY = 390` one-minute slots at daily volatility 3%, fixed true
spread 1%, and the `prob` value of that frequency; then applies each of
the four estimators with the paper's conventions (Eq. 26 zero-floor
applied to EDGE and CS via `paper_spread`; CS uses the overnight
adjustment). Built by `doit figure2`. Two runs of the same commit in
the locked software environment give the same table (seed is pinned to
2024).

**Grain.** One row per (prob, estimator). The `estimate` and
`true_spread` columns are in **proportion** (0.01 = 1%); `bias_pct` is
the signed difference in **percentage points** so prose can quote it
directly.

**Columns.**

| column | meaning |
|---|---|
| `prob` | probability that a one-minute slot trades (`trades_per_day / slots_per_day`) |
| `trades_per_day` | one of 12 log-spaced points: `1, 2, 3, 5, 7, 10, 15, 25, 50, 100, 200, 390` (both endpoints present; density matches the paper's Figure 2 markers) |
| `slots_per_day` | one-minute slots per bar (constant 390; persisted per-row for audit) |
| `estimator` | one of `EDGE`, `AR`, `CS`, `Roll` (paper's three main + Roll as an explicit extra comparison) |
| `convention` | exact call that produced `estimate`, e.g. `paper_spread(edge(sign=True))` or `paper_spread(corwin_schultz(overnight_adjust=True))`; persisted per-row so the reader can see which paper convention produced each cell without opening the source |
| `estimate` | single-series spread estimate from the whole `n_bars`-day series (proportion: 0.01 = 1%) |
| `true_spread` | fixed true spread (0.01 everywhere) |
| `bias_pct` | signed difference `(estimate - true_spread) * 100` in percentage points |
| `n_bars` | series length used (210,000 bars at the default; the paper's exact design) |
| `seed` | NumPy `default_rng` seed that produced the cell (2024 by default) |

**Cross-references.**

- The matplotlib plot is `_output/simulations/figure2.pdf`; the report
  (`reports/simulations.tex`) includes it with `\includegraphics`.
- The notebook `src/01_simulations_tour.ipynb.py` renders the same plot
  inline via `figure2.draw_figure2`.
- `simulations_table2.md` and `simulations_figure3.md` are the sister
  exhibits. They use the per-month aggregation design (mean/sd across
  simulated months), while this frame is the single-series design.
- The `monte_carlo.py` scope note explicitly flags the difference
  between its finite-sample bias/RMSE experiment and this
  paper-faithful Figure 2 reproduction.



## DataFrame Glimpse

```text
Rows: 48
Columns: 10
$ prob           <f64> 0.002564102564102564, 0.002564102564102564, 0.002564102564102564, 0.002564102564102564, 0.00512820512820513
$ trades_per_day <i64> 1, 1, 1, 1, 2
$ slots_per_day  <i64> 390, 390, 390, 390, 390
$ estimator      <str> 'EDGE', 'AR', 'CS', 'Roll', 'EDGE'
$ convention     <str> 'paper_spread(edge(sign=True))', 'abdi_ranaldo(default)', 'paper_spread(corwin_schultz(overnight_adjust=True))', 'roll(default)', 'paper_spread(edge(sign=True))'
$ estimate       <f64> 0.010302917782452741, 0.003109699998091407, 0.0, 0.006899012002086536, 0.0100457355118333
$ true_spread    <f64> 0.01, 0.01, 0.01, 0.01, 0.01
$ bias_pct       <f64> 0.030291778245274126, -0.6890300001908594, -1.0, -0.3100987997913464, 0.004573551183329784
$ n_bars         <i64> 210000, 210000, 210000, 210000, 210000
$ seed           <i64> 2024, 2024, 2024, 2024, 2024


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `zhenqili2004/p04_ardia_guidotti_kroencke_2024:sim_figure2_summary`, of pipeline `zhenqili2004/p04_ardia_guidotti_kroencke_2024`     |
| Where                          | `./_output/simulations/figure2.csv`                                                                 |
| Content                        | `sha256:7d28b9ea0b4486165578931b6394bc9e70b7e5406945d1c547b0270093b08bc0` · 5,520 bytes · 48 rows · 10 columns                                                               |
| Built by                       | `doit` in `zhenqili2004/p04_ardia_guidotti_kroencke_2024`                                 |
| Series                         | 10 columns documented                                             |



**Used by:** `zhenqili2004/p04_ardia_guidotti_kroencke_2024:chart/sim_figure2`



## Dataframe Manifest

| Dataframe Name                 | Figure 2: estimated spread of four estimators vs. trading frequency (single-series)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [sim_figure2_summary](../zhenqili2004--p04_ardia_guidotti_kroencke_2024/sim_figure2_summary.md)                                       |
| Sources                        | Simulation: simulate_ohlc (src/simulations/simulator.py), the paper's single-series design (not the monte_carlo.py finite-sample experiment)                                          |
| Providers                      | This project                                        |
| Tags                           | Part A, Replication, Simulation, Figure 2, Edge, Trading Frequency                                             |
| How is data pulled?            | Generated by src/simulations/figure2.py (doit figure2)                                                   |
| Dataframe Path                 | `./_output/simulations/figure2.csv`                                                        |


**Linked Charts:**


- [zhenqili2004/p04_ardia_guidotti_kroencke_2024:chart/sim_figure2](../../charts/zhenqili2004--p04_ardia_guidotti_kroencke_2024.sim_figure2.md)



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

