**What it is.** The Part A reproduction of Ardia, Guidotti & Kroencke (2024),
Figure 2 (p. 7): the estimated spread of four estimators (EDGE, AR, CS,
and Roll as an explicit extra comparison) as a function of trading
frequency, under the paper's single-series design. One row per (frequency,
estimator); every point on the paper's four curves comes from the
`estimate` column of this frame.

**Single-series design (Weijie's PR #13 review).** The paper's Figure 2
applies each estimator **once** to a whole 210,000-day series (10,000
months × 21 days) at each frequency. This is not interchangeable with the
finite-sample "average of many short-sample trials" design used by
`src/simulations/monte_carlo.py`: EDGE's efficient weighting and Eq. 26
final-truncation convention are nonlinear, so averaging estimates from
short samples does not converge to the same number as one estimate from
the pooled sample. This frame honours the paper's single-series design;
`_output/simulations/mc_*` files are the course's finite-sample
experiment.

**Provenance.** No external data. Prices are simulated by
`simulate_ohlc` (`src/simulations/simulator.py`). For each frequency,
`src/simulations/figure2.py` draws one `n_bars`-day series with
`TICKS_PER_DAY = 390` one-minute slots at daily volatility 3%, fixed true
spread 1%, and the `prob` value of that frequency; then applies each of
the four estimators with the paper's conventions (Eq. 26 zero-floor
applied to EDGE and CS via `paper_spread`; CS uses the overnight
adjustment). Built by `doit figure2`. Two runs of the same commit give
the same table (seed is pinned to 2024).

**Grain.** One row per (prob, estimator). The `estimate` and
`true_spread` columns are in **proportion** (0.01 = 1%); `bias_pct` is
the signed difference in **percentage points** so prose can quote it
directly.

**Columns.**

| column | meaning |
|---|---|
| `prob` | probability that a one-minute slot trades (`trades_per_day / slots_per_day`) |
| `trades_per_day` | one of 12 log-spaced points: `1, 2, 3, 5, 7, 10, 15, 25, 50, 100, 200, 390` (both endpoints required by Weijie's review; density matches the paper's Figure 2 markers) |
| `slots_per_day` | one-minute slots per bar (constant 390; persisted per-row for audit, as Weijie's review required) |
| `estimator` | one of `EDGE`, `AR`, `CS`, `Roll` (paper's three main + Roll as an explicit extra comparison) |
| `convention` | exact call that produced `estimate`, e.g. `paper_spread(edge(sign=True))` or `paper_spread(corwin_schultz(overnight_adjust=True))`; persisted per-row so the reader can see which paper convention produced each cell without opening the source |
| `estimate` | single-series spread estimate from the whole `n_bars`-day series (proportion: 0.01 = 1%) |
| `true_spread` | fixed true spread (0.01 everywhere) |
| `bias_pct` | signed difference `(estimate - true_spread) * 100` in percentage points |
| `n_bars` | series length used (2,100 bars at the committed default; 210,000 at `--full`) |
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
