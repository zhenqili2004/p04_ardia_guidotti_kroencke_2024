# Eight-estimator empirical Table 3

## Scope and sample decision

Table 3 now reports EDGE, OHLC, CHLO, OHL, CHL, AR, CS and ROLL, in the
paper's row order, followed by HJ. It uses Part B's existing adjusted monthly
estimates; no estimator formula, extraction, adjustment, or benchmark rule
changes here.

The source is Ardia, Guidotti and Kroencke (2024), *Efficient Estimation of
Bid-Ask Spreads from Open, High, Low, and Close Prices*,
[Journal of Financial Economics 161, 103916](https://doi.org/10.1016/j.jfineco.2024.103916),
Table 3 and Figure 4 captions (p. 10), Figure 5 caption (p. 11), and §5.1.
The captions require dropping a stock-month for every estimator when any
estimate is missing; Table 3 reports identical N across the eight methods. §5.1 also
explains common-sample exclusion and the absence of an arbitrary monthly
observation-count cutoff.

Accordingly, Table 3 and Figures 4-5 use `common_sample_8`, check it against finiteness of
all eight estimates, and require finite HJ. Final zero estimates remain in
N, descriptive statistics, correlations and FNPE. Existing method-specific
positive subsets for log errors remain unchanged. Missing component columns,
missing/inconsistent flags or negative final spreads fail explicitly rather
than silently reducing the comparison to four methods.

The matched `panel.parquet` still retains Part B's four-method sample and now
carries the component columns and `common_sample_8`. Table 3 and Figures 4-5
select the same eight-method subset from it. Figures 4-5 still plot EDGE, AR,
CS and ROLL; their correlations, window dates, Figure 4 minimum-stock count
and Figure 5 size-decile assignments now use the shared eligible observations.
The TAQ coverage denominator and saved four-method comparison retain the
broader panel. This avoids changing the coverage diagnostic when a component
is missing.

## Outputs

Under `OUTPUT_DIR/crsp_taq`, for each of `paper_window`, `extended`,
`post_paper`:

- `table3_<window>.csv`, `.tex`, `_caption.txt`: eight methods plus HJ.
- `table3_diffs_<window>.csv`: all eight methods and HJ against the paper's
  reference values. The documented sample mismatch and SE limitations remain.
- `table3_four_method_<window>.csv`: the previous four-method comparison.
- `table3_sample_counts.csv`: four-method N, eight-method N and additional
  losses from requiring all components, for each window.
- `summary.json`: Table 3 counts/results, with four-method counts and losses.
- `update_validation.json`: all eight methods, complete configured windows,
  and saved-table agreement with the selected panel.

`sample_counts.csv` additionally records the eight-method sample after the
four-method matching steps. Counts are generated, not hard-coded.

## Reproduce

For the complete dependency-driven pipeline, with the prescribed environment
and credentials configured:

```bash
python -m doit table3_update
```

With valid existing component-bearing monthly estimates and a completed TAQ
benchmark, regenerate only the downstream products without a new download:

```bash
# Set DATA_DIR and OUTPUT_DIR consistently to the completed cache/output roots.
python src/merge_crsp_taq.py
python src/analyze_crsp_taq.py
python src/validate_table3_update.py
```

The last command also requires the existing successful monthly and TAQ
validation JSON files under the same `OUTPUT_DIR`. The cached-input path does
not revalidate extraction or monthly estimation. An old panel without
components must be rebuilt with the first command. If the monthly partitions
lack components, run the monthly-estimation task first; do not fabricate
columns or alter manifests.

## Saved-data verification (December 8, 2026, Chicago)

This section is a dated record, not a guarantee of future rerun values.
Current sample counts are in `OUTPUT_DIR/crsp_taq/table3_sample_counts.csv`;
current correlations are in `OUTPUT_DIR/crsp_taq/table3_<window>.csv`.

The merge, reporting and update-validation entry points completed on the
existing 2024 monthly partitions and HJ benchmark. Isolated ignored data/output
roots preserved the previous run. Upstream validation JSONs were reused from
that run; WRDS extraction and monthly estimation were not repeated.

| Window | Four-method N | Eight-method N | Additional losses |
|---|---:|---:|---:|
| October 2003-December 2021 | 874,583 | 874,583 | 0 |
| January 2022-December 2024 | 148,536 | 148,536 | 0 |
| October 2003-December 2024 | 1,023,119 | 1,023,119 | 0 |

The three preserved four-method tables and the four Figure 4/5 CSVs are
byte-identical to the previous outputs. All core-method/HJ rows in the new
Table 3 also match the prior tables. All three tables contain nine rows
including HJ, with identical N and n_valid across those rows. Paper-difference
outputs contain every estimator. The update validator reports `passed: true`
with all eight methods. EDGE has the highest Pearson and Spearman correlation
in all three windows.

The following correlation values are generated from this run's Table 3 CSVs:

| Estimator | 2003-2021 Pearson (%) | 2022-2024 Pearson (%) |
|---|---:|---:|
| EDGE | 66.76 | 58.80 |
| OHLC | 58.33 | 53.07 |
| CHLO | 60.98 | 44.85 |
| OHL | 57.68 | 51.33 |
| CHL | 58.91 | 43.53 |
| AR | 55.81 | 43.62 |
| CS | 35.17 | 51.83 |
| ROLL | 42.55 | 26.28 |

The 1993-2003 TAQ gap, Table 4 production, Roll discrepancies and the
Appendix I.4 error-convention investigation remain outside this change.
Completing eight rows on our available sample is not a claim of exact
full-sample numerical replication.

## Review follow-up (December 9, 2026, Chicago)

Integrated main through `c40d952` (including #35 and #37), retaining #37's
dated run records and generated-results wording. Resolved the Table 3 update
document conflict, corrected the citations to the published JFE numbering,
and updated the ChartBook dictionaries and registrations for the eight-method
table, four-method audit tables and sample counts.

Figures 4-5 now use the same eligible stock-months as Table 3, retaining their
four plotted methods. The regression fixture contains a core-valid stock-month
with missing OHL and an extreme EDGE value: both figures must exclude it. A
second test verifies that Figure 4's 30-stock minimum is applied after component
exclusion (30 core-valid stocks minus one missing component leaves 29).

Verification in the existing local environment:

- Targeted Table 3/TAQ suite: **50 passed, 1 WRDS test deselected**.
- Full non-WRDS suite: **287 passed, 188 skipped, 1 deselected**. Skipped
  checks are not claimed as verified; this local environment lacks optional
  reference dependencies and the default output directory lacks built exhibits.
- Ruff passes. The ChartBook TOML parses and the added dictionary paths exist.
- Reran `merge_crsp_taq.py`, `analyze_crsp_taq.py` and
  `validate_table3_update.py` from the saved monthly estimates and HJ benchmark
  in ignored `_data/table3_review` / `_output/table3_review` directories.
  Reused the earlier upstream validation JSONs; no extraction or monthly
  estimation was rerun. The matched panel is identical, all **14 Table 3 /
  Figure 4-5 CSVs** are byte-identical to the previous run, and the update
  validator passes. Figure captions now state the shared sample.
- Sample counts remain 874,583 / 148,536 / 1,023,119 for paper / post-paper /
  extended windows, with zero additional component exclusions. These are
  observations from this dated run, not fixed expectations for new WRDS data.

Environment: Python 3.12.15; numpy 2.5.3, pandas 2.2.3, scipy 1.18.1, pyarrow 23.0.1, pytest 9.1.1. This is **not** the
new locked environment. An isolated `uv sync --locked` attempt could not find
Python 3.14.10 in installed interpreters or the installed uv download catalog;
the attempt to obtain a newer uv also failed. At that point the Python 3.14.10 locked-environment run and site build
were unverified. The subsequent validation record below supersedes that
environment limitation.

## Locked-environment validation (December 9, 2026, Chicago)

After updating uv, `uv sync --locked` succeeded with Python 3.14.10, NumPy
2.5.5, pandas 2.3.3, SciPy 1.18.1, PyArrow 26.0.1, matplotlib 3.11.2, pytest
9.2.0, Ruff 0.17.6, ChartBook 0.6.0 and bidask 2.1.5. The requirements export
matched `requirements.txt` exactly; Ruff passed. No lockfile, dependency,
Python-version or CI change was needed relative to #35. The session used a
writable temporary uv cache; the project environment and pins were unchanged.

**Empirical verification.** Reran the merge, analysis and update-validation
entry points on the existing cached monthly estimates and HJ benchmark. All
14 Table 3/Figure 4-5 CSVs were byte-identical to the previous run; maximum
absolute numerical difference was zero and `update_validation.json` passed.
The input coverage, monthly estimator coverage and TAQ validation reports were
also regenerated in the lock. TAQ matching counts and link reconciliation
were reused from the completed cache. No WRDS extraction, cleaning or monthly
estimation was repeated; this is not a fresh-data or clean-clone certification.

**Tests and generated results.** Built Table 2, Figures 2-3, simulation macros,
Monte Carlo results, all four extension experiments, verdicts and exhibits at
the configured default sizes. The full non-WRDS suite returned **642 passed,
9 skipped, 1 deselected** while the extension outputs were being built. After
they completed, reran `test_extension_exhibits.py` and
`test_extension_verdicts.py`: **50 passed, no skips**, including all nine
previously skipped checks. Thus all 651 distinct non-WRDS tests were exercised
successfully across these runs. Scientific extension verdicts still record
their observed failures; passing tests do not mean every hypothesis passed.

**#37 integration.** The seven Table 3-related catalog entries (three current
tables, three preserved four-method tables and sample counts) have existing
output files, data dictionaries and site-build dependencies. Dated run
records point to regenerated outputs; source/table/figure captions derive
statistics from the data. The documentation describes the eight-method
eligibility rule separately from the four plotted figure series.

**Notebook validation limitation.** Standard `nbconvert --execute` could not
start a Jupyter kernel because this session blocks binding its local socket.
Instead, all 13 Part A and 16 extension code cells executed in-process with
IPython in the locked environment. Rich outputs (generated Markdown, tables
and plots) were captured in the local notebooks, annotated with this mode,
and converted to HTML successfully. The standard notebook task still needs
to run outside the restricted session; its implementation was not changed.

**Site build.** After the user granted render-only trust for this worktree,
`uv run --locked chartbook docs build -f --strict` passed. All seven Table
3-related HTML catalog pages were generated and checked for the updated
eight-method and four-method audit documentation. The site used the locally
executed notebook outputs described above. Generated documentation and
licensed data remain untracked; no site was published.


**Chart asset correction found during site inspection.** The strict build
initially accepted eight PDF chart registrations but copied their bytes to
`.html` assets. This affected Figures 2-5 and the three coverage charts. Added
standalone HTML/SVG exports alongside the existing PDFs, switched the eight
ChartBook paths, and registered the HTML targets and dependencies in doit.
The strict site build passed again; all 13 served chart assets now contain
actual HTML/SVG, and all seven Table 3 catalog pages contain the updated
sample documentation. No dependencies or estimators changed. The empirical
CSV outputs remain byte-identical after regenerating the reports. A catalog
regression test checks every registered chart's extension and built content.


After this chart correction, the full non-WRDS suite passed **661 tests**,
with **3 chart-asset checks skipped** while their outputs were being generated
and **1 WRDS test deselected**. Once generation completed, all **13 chart-asset
tests passed**, covering those three skips: all **664 distinct non-WRDS tests**
passed across the final full run and follow-up. Ruff and `git diff --check`
also passed. The final strict site build and served-asset checks used the
corrected exports.
