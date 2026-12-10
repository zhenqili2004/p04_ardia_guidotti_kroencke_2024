# Dataframe: `P04:a_figure3` - Figure 3: dispersion of the eight estimators vs. the true spread


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T03:38:43+00:00" title="2026-12-10 03:38 UTC">2026-12-10</time></p>
```


**What it is.** The Part A reproduction of Ardia, Guidotti & Kroencke (2024),
Figure 3 (p. 8): the standard deviation of eight bid-ask spread estimators on
simulated months, as a near-continuous function of the true spread, under
frequent trading only. One row per (spread, estimator); every point on the
paper's eight curves comes from the `sd` column of this frame.

**Legend swap vs. Table 2.** Figure 3 uses GMM (Eq. 22 with identity
weighting matrix, i.e. the equal-weight average of EDGE's two moment
conditions) in place of Roll. The swap makes EDGE's variance-minimising
weighting visible: EDGE sits below every individual DGE; against GMM, see
the report's Figure 3 discussion. Roll is in Table 2 and absent here.

**Provenance.** No external data. Prices are simulated by `simulate_ohlc`
(`src/simulations/simulator.py`). For each spread, `src/simulations/figure3.py`
runs 2,000 months (10,000 with `--full`) of 21 daily bars × 390 one-minute
slots at daily volatility 3% with `prob = 1` (every slot trades), calls every
estimator with the paper's conventions (Eq. 26 zero-floor applied to EDGE,
CS and GMM via `paper_spread`; `sqrt(max(mean, 0))` applied to the four DGEs
via `_dge_spread`), and writes this summary. Built by `doit figure3`. Two
runs of the same commit in the locked software environment give the same
table (seed is pinned).

**Grain.** One row per (spread, estimator). Means and standard deviations
are in **percent** (0.50 = 0.50 percentage points of spread), not in basis
points.

**Columns.**

| column | meaning |
|---|---|
| `spread` | true bid-ask spread `S` (proportional: 0.005 = 0.5%); 16 values from 0.5% to 8.0% in 0.5% steps |
| `estimator` | one of `EDGE`, `AR`, `OHL`, `OHLC`, `GMM`, `CS`, `CHL`, `CHLO` (paper's legend order) |
| `mean` | mean estimate across `n_trials` simulated months, in **percent** |
| `sd` | standard deviation across those months, in **percent** (`ddof=1`); this is what the paper's Figure 3 plots on the y-axis |
| `n_valid` | number of months with a finite estimate; equals `n_trials` for every cell at this scale (frequent trading never leaves an estimator undefined) |
| `n_trials` | simulated months per spread (2,000 by default; the paper's design is 10,000, via `python src/simulations/figure3.py --full`) |
| `seed` | NumPy `default_rng` seed that produced the cell (2024 by default) |

**Cross-references.**

- The matplotlib plot is `_output/simulations/figure3.pdf`; the report
  (`reports/simulations.tex`) includes it with `\includegraphics`.
- The five Table 2 spreads (0.5%, 1%, 3%, 5%, 8%) are a subset of Figure 3's
  16 spreads, so Panel A sd columns in `simulations_table2.md` can be
  cross-read against the `sd` column here.
- The notebook `src/01_simulations_tour.ipynb.py` renders the same plot
  inline (the plotting code is factored into `figure3.draw_figure3`, which
  both `make_figure` and the notebook call).



## DataFrame Glimpse

```text
Rows: 128
Columns: 7
$ spread    <f64> 0.005, 0.005, 0.005, 0.005, 0.005
$ estimator <str> 'EDGE', 'AR', 'OHL', 'OHLC', 'GMM'
$ mean      <f64> 0.42953957606752075, 0.7137456224089126, 0.8078605894097547, 0.4631567846747797, 0.62314986890389
$ sd        <f64> 0.33561516295270927, 0.7710266493212276, 0.802698894019286, 0.400325920255143, 0.5736521123103395
$ n_valid   <i64> 2000, 2000, 2000, 2000, 2000
$ n_trials  <i64> 2000, 2000, 2000, 2000, 2000
$ seed      <i64> 2024, 2024, 2024, 2024, 2024


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `P04:a_figure3`, of pipeline `P04`     |
| Where                          | `./_output/simulations/figure3.csv`                                                                 |
| Content                        | `sha256:9c6f861fd7e0215ceaecd3b829b35bc336d833c0843ca1e44da31961c7d756b4` · 8,110 bytes · 128 rows · 7 columns                                                               |
| Built by                       | `doit` in `P04`                                 |
| Series                         | 7 columns documented                                             |



**Used by:** `P04:chart/sim_figure3`



## Dataframe Manifest

| Dataframe Name                 | Figure 3: dispersion of the eight estimators vs. the true spread                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [a_figure3](../P04/a_figure3.md)                                       |
| Sources                        | Simulation: simulate_ohlc (src/simulations/simulator.py), the paper's design                                          |
| Providers                      | This project                                        |
| Tags                           | Simulations                                             |
| How is data pulled?            | Generated by src/simulations/figure3.py (doit figure3)                                                   |
| Dataframe Path                 | `./_output/simulations/figure3.csv`                                                        |


**Linked Charts:**


- [P04:chart/sim_figure3](../../charts/P04.sim_figure3.md)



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

