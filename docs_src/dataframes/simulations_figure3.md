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
