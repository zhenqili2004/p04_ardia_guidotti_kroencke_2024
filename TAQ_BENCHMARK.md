# Part C: TAQ benchmark and empirical validation

Part C builds the HJ effective-spread benchmark from Daily TAQ, matches it to
Part B's PERMNO-month panel, keeps only stock-months that TAQ covers, and
produces Table 3 and Figures 4–5, both for the paper's sample period and for
the data released since. For the CRSP panel itself, see
[CRSP_DATA.md](CRSP_DATA.md).

## 1. Run it

Part B's monthly estimates must exist first (`python -m doit crsp_monthly`).
Then:

```bash
python -m doit pull_taq          # WRDS: IID spreads, TAQ master, WRDS link
python -m doit crsp_taq_report   # benchmark -> merged panel -> Table 3, Figs 4-5
python -m doit taq_validation    # coverage, reconciliation, sanity checks
python -m doit table4            # all eight estimators, panels A-E
```

Credentials follow Part B (`WRDS_USERNAME` in `.env` plus `~/.pgpass`).

## 2. Sources

| Extract | WRDS table | Use |
|---|---|---|
| `iid_YYYY` | `taqmsec.wrds_iid_YYYY` | Daily Holden–Jacobsen spreads; the paper's benchmark source |
| `master_YYYY` | `taqmsec.mastm_YYYY` | Symbol → CUSIP on each date (column names differ across years) |
| `link_YYYY` | `wrdsapps_link_crsp_taqm.taqmclink` | WRDS's own CRSP–TAQ link, used **only** to reconcile our match |

All spreads are proportions (`0.01 = 1%`), the same units as Part B.

## 3. Decisions

| Issue | Rule | Basis |
|---|---|---|
| **Start** | **October 2003** | Our WRDS subscription has Daily TAQ (`taqmsec`, from 2003-09-10) but not Monthly TAQ, which the paper uses for 1993–2003. We start at the first full Daily TAQ month and report the lost coverage rather than substitute another benchmark. |
| **End** | `TAQ_BENCHMARK_END` = **December 2024**; exhibits split at `PAPER_SAMPLE_END` = December 2021 (§4) | As of the December 7, 2026 WRDS queries (TABLE3_UPDATE.md), December 2024 was the last month in both CRSP's legacy daily file (`crsp.dsf`, which Part B reads) and WRDS's CRSP–TAQ link, while TAQ itself ran into 2026. Only months with a Part B estimate enter, so the effective end is the earlier of this and `CRSP_CORE_END`. |
| Daily spread | `effectivespread_percent_ave` (baseline); dollar- and share-weighted versions and time-weighted quoted spread kept as `hj_dw`, `hj_sw`, `qs` | Paper §5.1 does not name the weighting |
| Matching | Same date, TAQ master CUSIP[:8] = CRSP historical CUSIP, TAQ symbol root = CRSP ticker, within Part B's inclusive identifier interval | Paper §5.1 |
| Master gaps | In the November 2026 pull, WRDS's 2010 master lacked 138 trading days; on a day absent from the whole master, a symbol uses the nearest master date within 31 days (`nearest_master_date`, counted in `match_counts.csv`). The CRSP CUSIP + ticker check still applies | Keeps 2010 comparable to other years (without it, 2010 matched 0.74M vs ~1.6M symbol-days) |
| Ambiguity | A symbol-day matching several PERMNOs, or a PERMNO-day matching several symbols, is dropped and counted | No guessing |
| Monthly HJ | Each month, cap the pooled daily spreads at the 99.5th percentile (one-sided), then root mean square per stock | Paper §5.1 ("for each month, we winsorize ... and compute the root mean squared spread for each stock") |
| Sample | Inner join on `(permno, month)`. The saved panel retains the four-method `common_sample`; Table 3 and Figures 4-5 select `common_sample_8` and finite HJ, including zero estimates | JFE Table 3/Figure 4 captions (p. 10) and Figure 5 caption (p. 11) explicitly drop the stock-month for every estimator if any is missing; all eight rows have identical N |
| MAPE / RMSE | On log spreads: MAPE = mean \|log Ŝ − log S\| / \|log S\|, RMSE = √mean(log Ŝ − log S)²; months with a zero estimate are excluded (log undefined) | Paper cites Internet Appendix I.4, which we do not have; FNPE reports the excluded share |
| Size deciles (Fig. 5) | Shared with Table 4: final CRSP month within the window, including unmatched months; missing final size excluded without backfill; ties kept together | JFE Figure 5/Table 4 captions (pp. 11-12); per window, so the paper-window ranks don't use later market caps |

Table 3 reports EDGE, OHLC, CHLO, OHL, CHL, AR, CS and ROLL in paper order,
plus HJ. Component columns come directly from Part B's adjusted monthly
estimates; the reporting layer does not recalculate or average them. Missing
component columns or an inconsistent `common_sample_8` flag fail with a clear
error rather than silently reducing the comparison to four estimators.

Figures 4-5 use the same eight-method sample and retain four plotted lines.
TAQ coverage retains its established four-method denominator.
`table3_four_method_<window>.csv` preserves the prior Table 3 comparison;
`table3_sample_counts.csv` records four-method N, eight-method N and the
component-related loss for each window. Method-specific positive subsets for
log errors and the Appendix I.4 limitation are unchanged.

## 4. Sample windows

Every Table 3 and Figure 5 output is produced for three windows. Each Table 3
file records its `window`, `sample_start`, `sample_end` and `n_stock_months`,
so a stale or truncated run is visible in the file itself.

| Window | Months | Question it answers |
|---|---|---|
| `paper_window` | Oct 2003 – `PAPER_SAMPLE_END` (Dec 2021) | Do we reproduce the paper's Tables 3–4 on its sample period? |
| `extended` | Oct 2003 – the latest month with both CRSP and TAQ | Does the result hold on all data available today? |
| `post_paper` | After Dec 2021 only | Does EDGE still rank first on data the paper never saw? |

The committed Part B and TAQ windows now both end in December 2024, so
`post_paper` covers January 2022–December 2024. Run `python -m doit table3_update`
to build and validate all 36 months; see [TABLE3_UPDATE.md](TABLE3_UPDATE.md)
for migration from a 2021 cache. `post_paper` denotes data after the paper's
sample, including years before its 2024 publication. Figure 4 covers the whole span, with
a dashed line at the end of the paper's sample when later months exist.

## 5. Outputs

Data (`DATA_DIR`): `taq/raw/*`, `taq/benchmark/hj_monthly.parquet`
(`permno, month, hj, hj_dw, hj_sw, qs, n_taq_days, n_trades`), and
`crsp_taq/panel.parquet` (the four-method merged panel, now carrying
all eight estimate columns and both common-sample flags).

Reports (`OUTPUT_DIR`):

| File | Content |
|---|---|
| `taq/match_counts.csv` | TAQ symbol-days → with CUSIP → matched, ambiguity drops, by year |
| `taq/link_reconciliation.csv` | Agreement of our PERMNO with WRDS's link |
| `taq/validation_table.csv`, `coverage.pdf`, `validation.json` | Data-validation table, figure and pass/fail results |
| `crsp_taq/sample_counts.csv` | Step-by-step sample from Part B's universe to Table 3 |
| `crsp_taq/table3_{paper_window,extended,post_paper}.{csv,tex}` | Table 3 per window, with `sample_start`, `sample_end`, `n_stock_months`; per estimator, `n_valid` (non-missing months) and `n_log` (positive months, the MAPE/RMSE base) |
| `crsp_taq/table3_four_method_{window}.csv` | Prior four-method Table 3, retained for comparison |
| `crsp_taq/table3_sample_counts.csv` | Four-method and eight-method counts and component-related losses, per window |
| `crsp_taq/table3_diffs_{window}.csv` | Each cell vs the paper's Table 3: `ours`, `paper`, `diff`, `combined_se`, `diff_se`, `se_method`. The SEs are i.i.d. (mean: pooled; correlations: Fisher z; FNPE: binomial; none for Med, Sd, MAPE, RMSE, N), so they ignore within-stock and within-month dependence and are far too small; and the paper's values cover 1993–2021, so large `diff_se` mostly reflects the sample period. Table 4 Panel B (`simulations/paper_values_empirical.py`) is the like-for-like comparison |
| `crsp_taq/fig4.pdf` | Monthly cross-sectional correlation over the whole span |
| `crsp_taq/fig5.pdf`, `fig5_extended.pdf` | Size-decile correlation, paper window and extended window |
| `crsp_taq/fig5_size_decile_corr_*.csv`, `*_caption.txt`, `summary.json` | Decile tables for all three windows; captions and per-window totals generated from the numbers. `summary.json` is keyed by window (`{"paper_window": {...}, ...}`) |

## 6. Validation (thresholds fixed before the full data were examined)

| Check | Threshold |
|---|---|
| Share of Part B common-sample stock-months with HJ | ≥ 95% (paper matches 99%) |
| WRDS link names the same PERMNO as our match, among matches the link covers | ≥ 99% |
| Median HJ / quoted spread | ≤ 1 (effective spreads should not exceed quotes) |

The link omits some security types and covers only part of our symbol-day
matches; its coverage is reported (`link_coverage_%` in
`_output/taq/validation.json`), not counted as
disagreement. The first coded version divided by all our matches, which
mismeasured agreement; the denominator was corrected after the first full run,
with the threshold unchanged.

In the December 2026 October 2003–December 2024 run (TABLE3_UPDATE.md), the WRDS
link covered **71.44%** of our matched symbol-days. The **99.9863%** PERMNO
agreement is conditional on that covered subset; it is not independent
verification of every match. CRSP common-sample stock-month coverage was
**98.8033%**, and median HJ/quoted spread was **0.71346**. All three
pre-specified validation checks passed. A rerun's values are in
`_output/taq/validation.json`.

`src/tests/test_taq_benchmark.py` covers matching, HJ, merging and metrics on
hand-built data (runs in CI) and asserts `validation.json` when data exist.

## 7. Historical four-method results, paper window (November 28, 2026)

| Check / result | Value |
|---|---|
| Part B common-sample stock-months with HJ | 98.75% (paper: 99%) |
| WRDS link agreement / coverage of our matches | 99.98% / 72.0% |
| Median HJ / quoted spread | 0.74 (11.4% of stock-months above 1) |
| Final Table 3 sample | 874,583 stock-months, Oct 2003 – Dec 2021 |
| Pearson correlation with HJ: EDGE / AR / CS / ROLL | 66.8 / 55.8 / 35.2 / 42.6% |

EDGE has the highest Pearson and Spearman correlation and the lowest MAPE and
RMSE, the highest cross-sectional correlation in 98% of months and the highest
correlation in all 10 size deciles. Correlations are lower than the paper's
full-sample 78.9% because our sample starts in 2003. By the paper's own
subperiods (Table 4, Panel B), EDGE's correlation is 65.7 / 69.7 / 62.1 / 56.6%
for 2003–07 / 2008–11 / 2012–15 / 2016–21 versus the paper's
67.7 / 69.9 / 60.8 / 54.0%. Unlike the paper, CS (27.2%) rather than EDGE
(30.3%) has the lowest fraction of zero estimates in this recent sample.

## 8. Historical four-method results, extended and post-paper-sample windows (December 6, 2026)

This historical run used Part B's pipeline with `CRSP_CORE_END` moved to December 2024
locally, in a separate `DATA_DIR`. That endpoint is now committed, with a
`table3_update` completion task; the figures below remain the teammate's
recorded run, not a new run of that task. Re-pulling CRSP left every
2003–2021 number unchanged: the paper-window table is identical to §7.

A subsequent real-data execution of PR #27's `table3_update` task now also
passes and reproduces the counts and rounded Table 3 results below. See
[TABLE3_UPDATE.md](TABLE3_UPDATE.md#verified-real-data-execution) for its
validation evidence and the corrected monthly-window check.

| Check / result | Extended (Oct 2003 – Dec 2024) |
|---|---|
| Part B common-sample stock-months with HJ | 98.80% |
| WRDS link agreement / coverage of our matches | 99.99% / 71.4% |
| Median HJ / quoted spread | 0.71 (10.6% of stock-months above 1) |
| Final sample | 1,023,119 stock-months (148,536 after 2021) |

| Pearson / Spearman correlation with HJ (%) | EDGE | AR | CS | ROLL |
|---|---|---|---|---|
| Paper window, 2003–2021 | **66.8** / **53.9** | 55.8 / 41.4 | 35.2 / 33.6 | 42.6 / 28.2 |
| Extended, 2003–2024 | **65.6** / **53.5** | 53.9 / 40.6 | 35.9 / 35.1 | 40.0 / 27.3 |
| Post-publication, 2022–2024 | **58.8** / **51.3** | 43.6 / 36.0 | 51.8 / 43.5 | 26.3 / 22.5 |

The paper's ranking holds on data it never saw. In 2022–2024, EDGE keeps the
highest Pearson and Spearman correlation and the lowest MAPE (22.9%) and RMSE
(1.75). It ranks first in the monthly cross-section in 86% of the 36 months
(98% before 2022), and in all 10 size deciles of the extended window. The gap
has narrowed, however. CS rises to 51.8%, continuing its upward trend in the
paper's Table 4 Panel B (33.9% in 2003–07 to 39.3% in 2016–21), and it has the
lowest fraction of zero estimates (32.4% vs EDGE's 33.8%).

## 9. Known limits

- No 1993–2003 benchmark (see Window), so Table 3 covers a shorter, more
  recent and more liquid sample than the paper's 1,637,621 stock-months.
- Table 3 now includes all eight estimators; Figures 4-5 plot four of them on
  that same common sample.
- MAPE/RMSE follow our reading of the paper's text, not its appendix code.

## 10. Eight-method Table 3 completion

See [TABLE3_EIGHT_ESTIMATORS.md](TABLE3_EIGHT_ESTIMATORS.md) for the paper
sample rule, reproduction steps, saved-data verification and new component
results. This completes the eight rows on our available period; it does not
restore unavailable 1993-2003 TAQ data or resolve methodological discrepancies.

## 11. Table 4

[Table 4 documentation](TABLE4.md) describes all five panels, the actual size/
spread/trading-frequency quintiles, paper references, grouping choices and
recorded execution. Run `python -m doit table4`. The script reads the existing
eight-method matched panel and CRSP monthly-size data. Figure 5 now shares
Table 4's final-CRSP-size grouping convention; Table 3 and Figure 4 are unchanged.
