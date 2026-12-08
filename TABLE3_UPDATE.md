# Table 3 update: January 2022–December 2024

## Scope and sources

`python -m doit table3_update` builds the existing four-estimator Table 3
comparison (EDGE, AR, CS, Roll, plus HJ) for three windows:

| Output under `OUTPUT_DIR/crsp_taq` | Matched sample |
|---|---|
| `table3_paper_window.csv` / `.tex` | October 2003–December 2021 |
| `table3_post_paper.csv` / `.tex` | January 2022–December 2024 |
| `table3_extended.csv` / `.tex` | October 2003–December 2024 |
| `update_caption.txt` | Two sentences generated from the update's observed rankings |
| `update_validation.json` | Successful completeness check and realized window counts |

The paper period remains fixed by `PAPER_SAMPLE_END = 2021-12-31`.
`CRSP_CORE_END` and `TAQ_BENCHMARK_END` are committed at `2024-12-31`.
The April 1993 lag buffer, May 1993 CRSP analysis start, cleaning rules, spread
units, estimator conventions, and four-method common sample are unchanged.
Part C's shorter start reflects unavailable Monthly TAQ access. Here
`post_paper` means **after the paper's sample**, not after its 2024 publication.

The update uses legacy CRSP, explicitly selected by the PyDoit pull task:
`crsp.dsf` / `crsp.dsenames` (or the adapter's equivalent legacy schemas).
The user's live queries on December 7, 2026 (Chicago time) returned
`2024-12-31` for both `crsp.dsf` and
`wrdsapps_link_crsp_taqm.taqmclink`; `crsp.dsf_v2` returned `2025-12-31`.
Thus 2024 is the endpoint for this agreed legacy-data update, not a claim that
all CRSP data end in 2024. CIZ migration and 2025 are outside this change.

Part B also supplies OHL/CHL/OHLC/CHLO, but Part C does not yet include those
rows. This period update retains the established four-estimator comparison;
it does not claim eight-method Table 3 completeness.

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

PR #22 records a teammate's completed 2022–2024 run with 148,536 matched
stock-months and EDGE Pearson/Spearman correlations of 58.8%/51.3%. Those are
historical run evidence, not hard-coded expected results or a new execution
of this branch. This change makes the date settings and completion check
reproducible; its development checks use synthetic panels. A fresh WRDS run
remains necessary to confirm the current data vintage and all generated outputs.
