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
