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
the attempt to obtain a newer uv also failed. Therefore the Python 3.14.10
locked-environment run and the full ChartBook build remain unverified locally.
After syncing this branch, run `uv sync --locked` with current uv and rerun the
three entry points above using the same cached inputs; record the result
before treating the environment follow-up as complete.
