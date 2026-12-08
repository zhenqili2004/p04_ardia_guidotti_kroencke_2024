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
