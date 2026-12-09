# Table 4: all eight estimators, panels A-E

This follows the test scaffolding in PR #33 (`cf78e0c`) and depends on the
eight-method matched panel from PR #34 (updated through `172216d`). It supplies the production
writer, real quintiles, generated tables/captions and an always-run synthetic
pipeline test. It does not investigate or correct methodological discrepancies.

## Paper and sample

Source: Ardia, Guidotti and Kroencke (2024), published *Journal of Financial
Economics* Table 4 and caption (p. 12), §5.5
([DOI](https://doi.org/10.1016/j.jfineco.2024.103916)). Each cell is the pooled
Pearson correlation between the estimator and HJ across stock-months in that
group, in percent. It is not an average of stock-level correlations.

All eight estimators share the finite common sample required by the paper;
final zero estimates remain. `empirical_sample.table3_sample` supplies exactly
the same eligibility rule as Table 3. Any additional group-metadata exclusion
applies to every estimator, is confined to its panel, and is counted.

| Panel | Grouping | Implementation |
|---|---|---|
| A | NYSE, AMEX, NASDAQ | Historical `exchange_code` on each stock-month (1/2/3). A stock can change exchanges; unknown codes are excluded and counted. |
| B | The paper's seven periods | Exact calendar boundaries. Missing periods have zero observations and blank correlations. 2003-2007 is explicitly partial because our benchmark starts October 2003. The update has its own 2022-2024 row. |
| C | Five size quintiles | One assignment per stock, sorted by its last CRSP market cap inside the window. Read `crsp_daily/clean/monthly_size.parquet`, including CRSP months without a matched TAQ estimate. Do not substitute the last nonmissing cap if the final row is missing. |
| D | Five spread quintiles | One assignment per stock, sorted by its mean monthly HJ over the matched eight-method sample in that window. |
| E | Five trading-frequency quintiles | One assignment per stock, sorted by total monthly `n_trades` divided by total `n_taq_days` over that window. This is the daily-weighted mean, not an unweighted mean of monthly averages. |

Grouping follows the Table 4 caption. The paper does not specify tie handling,
missing final size, the assignment of exchange-switching stocks, or every
metadata boundary detail. Conservative explicit choices are:

- Equal-stock 20/40/60/80 percentiles, with ties kept together in the lower
  bucket; no arbitrary splitting by row order or PERMNO. Empty buckets remain
  visible with blank correlations rather than being relabeled or merged.
- Use only information within each reporting window for all groupings; the
  paper-window ranking never uses post-2021 information. This follows the
  caption's last observed period within the analysis window; it is not a claim
  to reproduce unavailable author scripts' unrestricted lifetime metadata.
- A missing/nonpositive/nonfinite final market cap excludes the stock only
  from Panel C. Missing/invalid monthly trade totals or day counts exclude the
  stock only from Panel E rather than computing an undisclosed partial average.
- Historical monthly exchange codes determine Panel A, avoiding a current-
  exchange assignment to a stock's entire history.

Figure 5 now uses this same final-CRSP-size and tie convention through
`empirical_groups.last_observed_size` and `quantile_groups`. It uses ten
buckets; Table 4 uses five. Both compute cutoffs across stocks in the same
eight-method window sample, omit the same stocks for missing final size, and
retain empty buckets. Figure 5 records its size exclusions in `summary.json`
and generated captions. This replaces Figure 5's earlier last-nonmissing
matched-month rule and row-order tie splitting; Table 3 and Figure 4 are
unchanged. The paper specifies the last observed period but leaves the
metadata universe, missing values and ties ambiguous. We retain the broader
CRSP history and do not substitute an earlier value or arbitrarily split ties.

## Reproduction

With credentials and the prescribed environment configured, the dependency-
driven command is:

```bash
uv run --locked doit table4
```

With a completed component-bearing matched panel and CRSP monthly-size cache,
set `DATA_DIR` and `OUTPUT_DIR` consistently, then regenerate without querying
WRDS:

```bash
uv run --locked python src/report_table4.py
```

An old four-method matched panel must first be rebuilt with
`python src/merge_crsp_taq.py` from the component-bearing monthly estimates.
The script fails on missing component columns or inconsistent common-sample
flags. If using a separate output directory, point saved-data tests at that
same directory; do not mistake skipped tests against an empty directory for
validation of real results.

## Outputs

All reports are under `OUTPUT_DIR/crsp_taq`. Each of `paper_window`, `extended`
and `post_paper` gets:

| File | Contents |
|---|---|
| `table4_panel_{a,b,c,d,e}_<window>.csv` | Wide table: group key, eight correlations in percent, stock-month/stock/month counts, realized dates and coverage status. Panel B also reports requested dates. |
| Matching `.tex` and `_caption.txt` | Booktabs fragments with panel titles and observed maxima in bold; captions report observed EDGE wins without assuming dominance. |
| `table4_<window>.csv`, `.tex`, `_caption.txt` | Combined five-panel table and captions. |
| `table4_diffs_<window>.csv` | Every cell against its paper reference, difference in percentage points, comparison basis, and existing tolerance outcomes where applicable. |
| `table4_cutoffs_<window>.csv` | Actual quintile boundaries and eligible stock counts. |
| `table4_sample_counts_<window>.csv` | Eight-method input count, included count and exclusions per panel. |
| `table4_validation.json` | Output schema/count accounting/readback success, sample sizes and existing numerical-pin failures. `passed` describes pipeline completion, not exact paper agreement. |

Stock-level assignments and their inputs are saved only locally under
`DATA_DIR/crsp_taq/table4_memberships_<window>.parquet`. These licensed-data
artifacts remain ignored; do not commit them.

The registered PyDoit targets cover all 67 outputs (63 reports, three local
membership files, and the completion marker), and dependencies include the
sample rule, window/report helpers, reference values and both input files.

## Comparisons and PR #33 tests

All 200 reference cells in the five paper panels were checked against the
source PDF text and rendered page. Newly added A/D/E values are descriptive
references, not new tolerance commitments.

The existing 3-percentage-point numerical checks remain restricted to EDGE,
AR, CS and ROLL in 2008-2011, 2012-2015 and 2016-2021. The three known ROLL
failures remain explicit. These are post-hoc engineering tolerances set after initial results were
seen; this work does not relabel them as prospectively registered or widen
them to make additional cells pass. All eight methods' differences are
reported regardless of whether a tolerance exists.

PR #33's tests are adapted with attribution:

- Actual Table 3 columns are `CorP (%)` and `CorS (%)`, not `Cor_P`/`Cor_S`.
- Panel C reads `table4_panel_c_paper_window.csv` and requires exactly five
  quintiles; Figure 5's ten deciles are not a substitute.
- Ordinal tests compare all eight estimators and fail on missing rows/values.
  Numerical tolerance checks preserve the original four-method scope.
- Missing proprietary outputs may skip saved-data checks, but
  `test_table4_production.py` always exercises the writer, grouping, exclusions,
  pooling, I/O, stale-marker removal and dependency graph on synthetic data.

## Recorded saved-data execution (December 8, 2026, Chicago)

The writer completed on the existing eight-method panel and CRSP monthly-size
cache in isolated ignored directories. It did not extract WRDS data or rerun
monthly estimation. This historical run predates locked-environment verification; the review
follow-up below records the subsequent locked run. Current rerun results live
in `table4_sample_counts_*.csv`, `table4_diffs_*.csv` and
`table4_validation.json` under `OUTPUT_DIR/crsp_taq`; the numbers below are a
dated observation, not assertions about future runs.

| Window | Shared stock-months | Panel C included | Other panels included |
|---|---:|---:|---:|
| `paper_window` | 874,583 | 874,468 | 874,583 |
| `extended` | 1,023,119 | 1,023,119 | 1,023,119 |
| `post_paper` | 148,536 | 148,536 | 148,536 |

The paper-window Panel C exclusions are 115 stock-months with unavailable
final market capitalization. The other panels retain the full common sample.

Observed groups in which EDGE leads or ties (defined correlations only):

| Panel | Paper window | 2022–2024 update |
|---|---:|---:|
| A | 2/3 | 3/3 |
| B | 4/4 | 1/1 |
| C | 5/5 | 4/5 |
| D | 4/5 | 3/5 |
| E | 5/5 | 2/5 |

The output preserves exceptions: for example, paper-window AMEX has CHLO
57.68% versus EDGE 55.06%; update size quintile 4 has CS 30.38% versus EDGE
28.62%. These are observed results, not corrected to match the paper.

Verification:

- Focused suite: **114 passed, 3 expected failures, 1 WRDS test deselected**.
  The expected failures are the three existing Roll numerical discrepancies.
  The only warning is an existing NumPy timedelta deprecation in the TAQ builder.
- Saved-data PR #33 checks within that suite: **14 passed, 3 expected failures,
  no skips**. Eight synthetic production tests run independently of licensed data.
- All 200 paper reference cells agree with the supplied PDF.
- All three combined LaTeX tables compile with booktabs and were visually
  checked. A temporary refreshed TeX format was used because the installed
  cached format predates its support files; the global TeX installation was
  not modified.


## Review follow-up and locked run (December 9, 2026, Chicago)

Integrated PR #34 through `172216d`, including merged #35/#37 and its chart
exports. The size-grouping discrepancy is resolved by sharing final CRSP
size selection and quantile construction between Figure 5 and Table 4. The
published captions use the same last-observed-period wording; the handling
of unmatched months, missing final values and ties remains an explicit
conservative implementation choice, not an asserted author convention.

`uv sync --locked` passed with Python 3.14.10 and the unchanged #35 lock;
the frozen requirements export matched `requirements.txt` exactly. Reused
the existing locked virtual environment and a writable temporary uv cache.
Ran `uv run --locked doit -s table4` and, separately,
`uv run --locked doit -s crsp_taq_report` against cached inputs under
`_data/review` / `_output/review`. The single-task flag deliberately skipped
upstream extraction and estimation tasks. Table 4's schema, counts and saved
output readback validation passed; all 67 task targets exist. No fresh WRDS
pull, cleaning, or monthly estimation was performed.

All **27 Table 4 CSVs are byte-identical** to the original dated run. Table 3
and Figure 4 CSVs are also unchanged. Figure 5 now uses the same final-size
exclusions as Table 4 Panel C; changes are recorded rather than adjusted to
improve agreement:

| Window | Excluded for final size (stock-months) | Largest Figure 5 correlation change (percentage points) |
|---|---:|---:|
| Paper | 115 | 0.229041 |
| Extended | 0 | 1.262240 |
| Post-paper | 0 | 0.285183 |

The full non-WRDS suite returned **674 passed, 13 skipped, 3 expected failures,
1 deselected**. The 13 skips were chart assets not yet exposed at the default
catalog paths. Once those paths referenced this worktree's built reports,
all **22 chart-asset and Table 4 production tests passed without skips**,
including the 13 skipped tests. Across these runs, **687 distinct tests
passed**, and the three existing Roll expected failures remain. The shared
size regression checks unmatched final CRSP months, missing final cap,
future data exclusion, ties, row-order invariance and empty deciles. Doit
dependency checks cover the shared helper and monthly-size file for both
Table 4 and Figure 5. Ruff and `git diff --check` pass.

The cached simulation and extension artifacts were reused from #34; they
were not rebuilt here. Chart HTML/SVG assets were checked, but a new strict
site build and the standard Jupyter kernel task were not rerun in this
worktree. Table 4's site registration and inclusion in the main report remain
the reviewer's stated follow-ups. Keep #36 stacked on #34 until #34 merges;
then retarget it to `main` before deleting its base branch.
