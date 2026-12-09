# Table 3 update: January 2022–December 2024

## Scope and sources

`python -m doit table3_update` builds the eight-estimator Table 3
comparison (EDGE, OHLC, CHLO, OHL, CHL, AR, CS, Roll, plus HJ) for three windows:

| Output under `OUTPUT_DIR/crsp_taq` | Matched sample |
|---|---|
| `table3_paper_window.csv` / `.tex` | October 2003–December 2021 |
| `table3_post_paper.csv` / `.tex` | January 2022–December 2024 |
| `table3_extended.csv` / `.tex` | October 2003–December 2024 |
| `update_caption.txt` | Two sentences generated from the update's observed rankings |
| `update_validation.json` | Successful completeness check and realized window counts |

The rubric's committed `START_DATE = 1993-05-01` and `END_DATE = 2024-12-31`
define the CRSP analysis window; `CRSP_CORE_START`/`CRSP_CORE_END` alias them.
The paper period remains fixed by `PAPER_SAMPLE_END = 2021-12-31`.
`TAQ_BENCHMARK_END` is also committed at `2024-12-31`.
The April 1993 lag buffer, May 1993 CRSP analysis start, cleaning rules, spread
units and estimator conventions are unchanged. Table 3 now uses the eight-method
common sample described in [TABLE3_EIGHT_ESTIMATORS.md](TABLE3_EIGHT_ESTIMATORS.md);
the four-method baseline is saved separately.
Part C's shorter start reflects unavailable Monthly TAQ access. Here
`post_paper` means **after the paper's sample**, not after its 2024 publication.

The update uses legacy CRSP, explicitly selected by the PyDoit pull task:
`crsp.dsf` / `crsp.dsenames` (or the adapter's equivalent legacy schemas).
The user's live queries on December 7, 2026 (Chicago time) returned
`2024-12-31` for both `crsp.dsf` and
`wrdsapps_link_crsp_taqm.taqmclink`; `crsp.dsf_v2` returned `2025-12-31`.
Thus 2024 is the endpoint for this agreed legacy-data update, not a claim that
all CRSP data end in 2024. CIZ migration and 2025 are outside this change.

Table 3 now includes Part B's OHL/CHL/OHLC/CHLO estimates. All eight methods
share one finite sample; the completion validator checks every row against
that sample. Historical execution evidence below refers to the original
four-method update; the eight-method follow-up is documented separately.

## Run from a clean clone

Follow README's environment and WRDS credential setup, then run:

```bash
python -m doit table3_update
```

The file-dependency graph extracts CRSP and TAQ, cleans the daily panel,
estimates monthly spreads, builds the matched panel, produces Table 3 and
Figures 4–5, and runs both monthly CRSP and TAQ validation before declaring
the update complete. Approve WRDS Duo when prompted. Data remain local.

## Run alongside an existing 2021 cache

The raw manifest deliberately rejects a different source/window. Preserve
the old cache and choose fresh paths; do not edit its manifest or symlink its
bounded identifier history into the longer window. From the repository root:

```bash
export DATA_DIR="$PWD/_data/table3_update_2024"
export OUTPUT_DIR="$PWD/_output/table3_update_2024"
python -m doit table3_update
```

These locations are inside the repository's ignored data/output roots. Keep
the same exports for subsequent commands in this shell; child tasks inherit
them. A rerun reuses matching completed partitions. This first run re-pulls
the full configured period rather than mutating the older cache. Stop on an
error and inspect it; no credential edits are needed merely because a
restricted execution environment cannot resolve the WRDS hostname.

## Completion and interpretation

The final task requires all 36 update months and every configured paper-window
month, unique PERMNO/month-end keys, finite nonnegative common-sample spreads,
successful upstream validations, and agreement of each saved Table 3 CSV with
the current panel. It removes any old update success marker before checking.
It does **not** require EDGE to win: the conclusion lists the observed leaders
(including ties) for Pearson, Spearman, log-spread MAPE and log-spread RMSE.
Existing zero-estimate exclusions from log errors and the appendix-methodology
limitation remain as documented in TAQ_BENCHMARK.md.

## Historical four-method real-data execution (December 7–8, 2026)

This section records one run; a rerun's values are in
`_output/crsp_taq/update_validation.json`, `update_caption.txt` and the
`table3_*.csv` files. The pipeline completed using a teammate's WRDS extraction
in the separate directories above, on PR #27 base commit `3d024d3` plus the monthly
validation fix described below. The original run completed extraction,
cleaning, monthly estimation and TAQ matching, then stopped because
`validate_crsp_monthly.py` still required the old **344-month** paper window.
The saved data correctly covered **380 months**, May 1993–December 2024.

The validator now compares the exact saved month-end keys with the committed
`CRSP_CORE_START`/`CRSP_CORE_END` window, reporting missing and unexpected
months. It does not merely replace 344 with 380: a wrong month cannot pass by
preserving the count. Resuming `python -m doit table3_update` reused the
completed extraction and estimation tasks without another WRDS connection.
The resumed task exited successfully and produced all three CSV/LaTeX tables,
Figures 4–5, `update_validation.json` (`passed: true`) and `update_caption.txt`.

| Window | Months | Matched stock-months | EDGE Pearson / Spearman (%) |
|---|---:|---:|---:|
| October 2003–December 2021 | 219 | 874,583 | 66.76 / 53.89 |
| January 2022–December 2024 | 36 | 148,536 | 58.80 / 51.33 |
| October 2003–December 2024 | 255 | 1,023,119 | 65.58 / 53.47 |

The CRSP monthly validator passed on **1,862,554 stock-months**, with no
missing/unexpected months or other failures. TAQ checks passed: 98.8033%
CRSP common-sample coverage, 99.9863% agreement among matches covered by the
WRDS link, and median HJ/quoted spread of 0.71346. The final update validator
recomputed each saved Table 3 from the matched panel and verified every
configured month. These counts and rounded results agree with the earlier
PR #22 run; they are now also observed in this execution.

In 2022–2024, EDGE leads all four comparison criteria: Pearson correlation
58.80%, Spearman correlation 51.33%, log-spread MAPE 22.89% and log-spread
RMSE 1.75. This supports the paper's ranking among the four implemented
methods in the update period; it is not an eight-estimator or full-1993-start
replication. The endpoint remains 2024 because this update uses the common
accessible legacy CRSP/WRDS-link window, even though CIZ CRSP reaches 2025.

Initial verification of the fix: **19 tests passed** across monthly-window
regressions, Table 3 update tests and the CRSP task graph. The review revision
expanded this to **97 passed, one WRDS test deselected** across Part B and Part C;
Ruff and `git diff --check` passed. Tests cover both the 344- and 380-month
windows, missing first/internal/last months, equal-count substitutions with an
out-of-window or non-month-end date, and an empty window. The production
validator entry point is also exercised using real synthetic Parquet partitions.
Caption tests cover all/partial/no EDGE leads and ties, and a fresh-process
import check blocks the WRDS pull module and database driver. Execution used
a local environment, not the pinned one;
the pinned project environment and optional live R-reference checks were not
run. Raw data and generated artifacts remain in ignored local directories.

The review revision includes the exact monthly-validator fix used in the
successful run. Aligning the rubric's date names leaves the effective CRSP,
TAQ and paper boundaries unchanged. Report JSON writing now lives in the
stdlib-only `report_io.py`, used by the analysis and update-validation modules;
both tasks track this helper as a file dependency. The caption says "all four"
when EDGE leads or ties on every criterion.

After these review changes, `validate_crsp_monthly.py`,
`report_taq_validation.py`, `analyze_crsp_taq.py` and
`validate_table3_update.py` were rerun on the saved real-data inputs. All
passed; all **six Table 3 CSVs** (three tables and three paper-difference
tables) were byte-identical to the completed run. The caption was regenerated
with the revised wording. This follow-up revalidated and regenerated reports;
it did not repeat WRDS extraction or monthly estimation.
