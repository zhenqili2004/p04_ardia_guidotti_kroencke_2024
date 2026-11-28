# Part C: TAQ benchmark and empirical validation

Part C builds the HJ effective-spread benchmark from Daily TAQ, matches it to
Part B's PERMNO-month panel, keeps only stock-months that TAQ covers, and
produces Table 3 and Figures 4–5. For the CRSP panel itself, see
[CRSP_DATA.md](CRSP_DATA.md).

## 1. Run it

Part B's monthly estimates must exist first (`python -m doit crsp_monthly`).
Then:

```bash
python -m doit pull_taq          # WRDS: IID spreads, TAQ master, WRDS link
python -m doit crsp_taq_report   # benchmark -> merged panel -> Table 3, Figs 4-5
python -m doit taq_validation    # coverage, reconciliation, sanity checks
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
| **Window** | **October 2003 – December 2021** | Our WRDS subscription has Daily TAQ (`taqmsec`, from 2003-09-10) but not Monthly TAQ, which the paper uses for 1993–2003. We start at the first full Daily TAQ month and report the lost coverage rather than substitute another benchmark. |
| Daily spread | `effectivespread_percent_ave` (baseline); dollar- and share-weighted versions and time-weighted quoted spread kept as `hj_dw`, `hj_sw`, `qs` | Paper §5.1 does not name the weighting |
| Matching | Same date, TAQ master CUSIP[:8] = CRSP historical CUSIP, TAQ symbol root = CRSP ticker, within Part B's inclusive identifier interval | Paper §5.1 |
| Ambiguity | A symbol-day matching several PERMNOs, or a PERMNO-day matching several symbols, is dropped and counted | No guessing |
| Monthly HJ | Each month, cap the pooled daily spreads at the 99.5th percentile (one-sided), then root mean square per stock | Paper §5.1 ("for each month, we winsorize ... and compute the root mean squared spread for each stock") |
| Sample | Inner join with Part B on `(permno, month)`; keep finite HJ and Part B's `common_sample` | "Remove what TAQ does not have"; paper drops a stock-month for all estimators if any is missing |
| MAPE / RMSE | On log spreads: MAPE = mean \|log Ŝ − log S\| / \|log S\|, RMSE = √mean(log Ŝ − log S)²; months with a zero estimate are excluded (log undefined) | Paper cites Internet Appendix I.4, which we do not have; FNPE reports the excluded share |
| Size deciles (Fig. 5) | Rank stocks by Part B's `last_observed_size` market cap | Paper §5.4 (last listing date) |

## 4. Outputs

Data (`DATA_DIR`): `taq/raw/*`, `taq/benchmark/hj_monthly.parquet`
(`permno, month, hj, hj_dw, hj_sw, qs, n_taq_days, n_trades`), and
`crsp_taq/panel.parquet` (the merged analysis panel).

Reports (`OUTPUT_DIR`):

| File | Content |
|---|---|
| `taq/match_counts.csv` | TAQ symbol-days → with CUSIP → matched, ambiguity drops, by year |
| `taq/link_reconciliation.csv` | Agreement of our PERMNO with WRDS's link |
| `taq/validation_table.csv`, `coverage.pdf`, `validation.json` | Data-validation table, figure and pass/fail results |
| `crsp_taq/sample_counts.csv` | Step-by-step sample from Part B's universe to Table 3 |
| `crsp_taq/table3.*`, `fig4.pdf`, `fig5.pdf`, `*_caption.txt` | Main exhibits with code-generated captions |

## 5. Validation (thresholds fixed before the full data were examined)

| Check | Threshold |
|---|---|
| Share of Part B common-sample stock-months with HJ | ≥ 95% (paper matches 99%) |
| WRDS link names the same PERMNO as our match | ≥ 99% |
| Median HJ / quoted spread | ≤ 1 (effective spreads should not exceed quotes) |

`src/tests/test_taq_benchmark.py` covers matching, HJ, merging and metrics on
hand-built data (runs in CI) and asserts `validation.json` when data exist.

## 6. Known limits

- No 1993–2003 benchmark (see Window), so Table 3 covers a shorter, more
  recent and more liquid sample than the paper's 1,637,621 stock-months.
- The paper's component estimators (OHL, CHL, OHLC, CHLO) are not in Part B's
  panel, so Table 3 has four estimator rows rather than eight.
- MAPE/RMSE follow our reading of the paper's text, not its appendix code.
