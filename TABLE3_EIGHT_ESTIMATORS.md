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
CS and ROLL. Correlations and Figure 4's minimum-stock count use the shared
eligible observations. Figure 5's cutoffs use those stocks, while each stock's
size comes from its final CRSP month within the reporting window, including
months without a TAQ match. Missing final size is excluded without backfill,
and ties stay together, using the same helper as Table 4 Panel C.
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

The 1993-2003 TAQ gap, Roll discrepancies and the
Appendix I.4 error-convention investigation remain outside this change.
Completing eight rows on our available sample is not a claim of exact
full-sample numerical replication.

On December 9, 2026, a locked-environment rerun after applying the shared
sample to Figures 4-5 left all 14 result CSVs byte-identical. The subsequent
Figure 5 size-definition update and its observed effects are recorded in
[TABLE4.md](TABLE4.md).
