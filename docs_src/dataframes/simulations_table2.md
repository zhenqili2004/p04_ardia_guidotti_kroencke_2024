**What it is.** The Part A reproduction of Ardia, Guidotti & Kroencke (2024),
Table 2 (p. 8): the mean and standard deviation of eight bid-ask spread
estimators on simulated months, at five true spreads × two trading
frequencies. One row per (panel, spread, estimator); every cell of the
paper's Table 2 is a (mean, sd) pair from this frame.

**Provenance.** No external data. Prices are simulated by `simulate_ohlc`
(`src/simulations/simulator.py`, a port of the author's R `sim()`). For each
panel × spread cell, `src/simulations/table2.py` runs 2,000 months of 21
daily bars × 390 one-minute slots at daily volatility 3%, calls every
estimator with the paper's conventions (Eq. 26 zero-floor on negative
squared-spread estimates for EDGE, CS and GMM; `sqrt(max(mean, 0))` for the
four DGEs), and writes this summary. Built by `doit table2`. Two runs of the
same commit in the locked software environment give the same table
(seed is pinned).

**Grain.** One row per (panel, spread, estimator). Means and standard
deviations are in **percent** (0.50 = 0.50 percentage points of spread), not
in basis points.

**Columns.**

| column | meaning |
|---|---|
| `panel` | `A` for frequent trading (`prob = 1`), `B` for infrequent trading (`prob = 0.01`, about 3.9 observed trades per day) |
| `spread` | true bid-ask spread `S` (proportional: 0.005 = 0.5%) |
| `estimator` | one of `EDGE`, `OHLC`, `CHLO`, `OHL`, `CHL`, `AR`, `CS`, `Roll` (paper's column order) |
| `mean` | mean estimate across `n_trials` simulated months, in **percent** |
| `sd` | standard deviation across those months, in **percent** (`ddof=1`) |
| `n_valid` | number of months with a finite estimate; equals `n_trials` for every cell at this scale |
| `n_trials` | simulated months per cell (2,000 by default; the paper's own design uses 10,000, available via `python src/simulations/table2.py --full`) |
| `seed` | NumPy `default_rng` seed that produced the cell (2024 by default) |

**Cross-references.**

- The LaTeX layout of this table is written by the same script as
  `_output/simulations/table2.tex`; the report (`reports/simulations.tex`)
  imports it with `\input`.
- The five spreads here are a subset of Figure 3's 16 spreads
  (0.5%–8.0% in 0.5% steps), so Panel A sd columns can be cross-read
  against `simulations_figure3.md`.
- Pre-registered tolerances (20 bps absolute for the mean, 35% relative for
  the sd) and the per-cell diff against the paper are in
  `_output/simulations/table2_diffs.csv`.
