# Dataframe: `P04:a_figure2` - Figure 2: estimated spread vs. trading frequency


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T03:39:26+00:00" title="2026-12-10 03:39 UTC">2026-12-10</time></p>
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
$ estimate       <f64> 0.010302917782452743, 0.0031096999980914078, 0.0, 0.00689901200208654, 0.0100457355118333
$ true_spread    <f64> 0.01, 0.01, 0.01, 0.01, 0.01
$ bias_pct       <f64> 0.0302917782452743, -0.689030000190859, -1.0, -0.310098799791346, 0.004573551183329784
$ n_bars         <i64> 210000, 210000, 210000, 210000, 210000
$ seed           <i64> 2024, 2024, 2024, 2024, 2024


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `P04:a_figure2`, of pipeline `P04`     |
| Where                          | `./_output/simulations/figure2.csv`                                                                 |
| Content                        | `sha256:426eb7c186785d14ad67d424abbe534aff1100c99a2d9cef6b56cf7162bf974b` · 5,568 bytes · 48 rows · 10 columns                                                               |
| Built by                       | `doit` in `P04`                                 |
| Series                         | 10 columns documented                                             |



**Used by:** `P04:chart/sim_figure2`



## Dataframe Manifest

| Dataframe Name                 | Figure 2: estimated spread vs. trading frequency                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [a_figure2](../P04/a_figure2.md)                                       |
| Sources                        | Simulation: simulate_ohlc (src/simulations/simulator.py), the paper's single-series design (not the monte_carlo.py finite-sample experiment)                                          |
| Providers                      | This project                                        |
| Tags                           | Simulations                                             |
| How is data pulled?            | Generated by src/simulations/figure2.py (doit figure2)                                                   |
| Dataframe Path                 | `./_output/simulations/figure2.csv`                                                        |


**Linked Charts:**


- [P04:chart/sim_figure2](../../charts/P04.sim_figure2.md)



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

