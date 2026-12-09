# Part B: monthly implementation and validation

For the **panel definition, every data decision, column meanings, outputs and
reproduction commands**, read [CRSP_DATA.md](CRSP_DATA.md). That is the main
teammate guide. This appendix records implementation and test details.

For confirmed differences in the original formula functions and the choices
used in Part B, see [ESTIMATOR_DECISIONS.md](ESTIMATOR_DECISIONS.md).

The latest saved-panel validation includes the **2022–2024 update**: all
**1,862,554 stock-months across 380 months** passed. The 344-month results
below are historical paper-window runs; see the final section for the update.

## Python production code and Part A integration

| File | Responsibility |
|---|---|
| `src/pull_crsp_daily.py`, `src/crsp_schema.py` | Schema checks, extraction and source mapping |
| `src/clean_crsp_daily.py` | Historical join, cleaning, audits and size snapshots |
| `src/estimate_crsp_monthly.py` | Pack stock-months, build four variants and retain the full eligible universe |
| `src/estimators/monthly_batch.py` | Batched EDGE, AR, CS, Roll and OHL/CHL/OHLC/CHLO calculations |
| `src/validate_crsp_monthly.py` | Full-panel invariants and optional author-R comparison |
| `src/report_crsp_coverage.py`, `src/report_crsp_monthly.py` | Coverage and sensitivity reports |
| `dodo.py` | Dependencies and reproducible task entry points |

Batched calculations avoid millions of scalar Python calls. EDGE uses the local
Part A algebra and is tested against its scalar implementation; AR is also
checked against the local scalar function. Original Part A functions and
simulation code were preserved. Their Roll and CS defaults differ from the
empirical conventions documented in CRSP_DATA.md; this work does not validate
or correct their simulation results. Independent derivation and full Part A
replication remain separate deliverables.

## Reference provenance and checks

Unmodified author R functions and MIT license are stored in
`src/tests/reference_bidask/`, pinned to commit
[`1caba55d63ebab6c855536be51c43bdfc48d2dec`](https://github.com/eguidotti/bidask/tree/1caba55d63ebab6c855536be51c43bdfc48d2dec/r/R).
`PROVENANCE.md`, `generate_monthly_fixture.R` and `generate_component_fixture.R`
document the synthetic fixtures.
R is a test oracle, not a production dependency.

The original four-method checks comprised (the component verification is
recorded separately below):

- **24 focused tests:** 12 daily-data tests, seven estimator tests and five
  monthly-pipeline tests. Cases cover history, invalid prices, missing opens,
  signed conversions, local scalar agreement, split invariance, boundary
  ownership, gaps, invalid factors, unavailable months and missing size.
- **Full saved monthly panel:** keys, universe, nonnegative final estimates,
  exact signed-to-final transformations, status/availability agreement,
  common-sample flags and invalid-factor handling. All 1,711,915 rows passed.
- **Real-data R comparison:** eight baseline-computable months per year,
  fixed-seed sample of 232. Signed outputs are compared before zero clipping.
  Maximum absolute differences: EDGE 4.44e-16, Roll 3.75e-16, AR 1.24e-15,
  CS 2.50e-16. This checks arithmetic on identical inputs, not the original
  paper's preprocessing, sample or benchmark accuracy.

Signed-root tolerances are `atol=1e-12, rtol=1e-10`. One analytically zero
synthetic EDGE case is ill-conditioned under square-root conversion; its
underlying squared moment is checked against zero at 1e-17 instead. These
choices were fixed during synthetic testing before the empirical comparison.
Offline tests use saved synthetic reference values and require neither R nor
Python `bidask`. Python `bidask` was absent from the `finm` environment; existing
Part A package tests were not counted as passed.

```bash
# Offline focused tests; no WRDS access or price-panel download.
python -m pytest src/tests/test_crsp_daily.py src/tests/test_monthly_estimators.py src/tests/test_crsp_monthly.py src/tests/test_monthly_components.py -q

# Full-panel checks plus live author-R comparison on saved local inputs.
# This optional command requires Rscript and data.table.
python src/validate_crsp_monthly.py --r-reference
```

Normal full-panel validation is already a dependency of
`python -m doit crsp_monthly_report`. R comparison results are stored separately
in `r_validation.json` with the monthly provenance fingerprint.

## Observed convention sensitivity

These comparisons use the common-sample intersections specified in CRSP_DATA.md.
They are differences between conventions, not errors relative to TAQ.

| EDGE alternative versus baseline | Observed difference |
|---|---|
| Raw prices | 0.55% of paired months change above threshold; mean increase 0.55 bp |
| Prior-month lags | 76.12% change; median absolute difference 4.01 bp |
| Exclude moments across missing sessions | 14.23% change; 95th percentile absolute difference 48.46 bp |
| Modulus instead of final zero truncation | 25.88% change; mean increase 33.66 bp |

Tail differences remain uncapped in `sensitivity_comparison.csv`. A local Apple
split check (PERMNO 14593, August 28–31, 2020) confirmed dividing by CFACPR gave
about $124.81 before and $129.04 after the factor changed from four to one.
This checks adjustment direction for that case; it is not external validation
or an explanation of the 11 securities with zero factors.

## PR #3 review revision

Part B tasks now express ordering solely through `file_dep`/`targets`.
The monthly report explicitly depends on `crsp_monthly/validation.json`;
its validation must succeed before the report runs. A new offline task-graph
test uses the actual task definitions with temporary placeholder outputs to
check ordering, cached reruns and validation-triggered rebuilding, without
connecting to WRDS or replacing existing data. The 24-test count above refers
to the original run, before this additional test.

The branch incorporates merged main changes, including CI on every push/PR and
the explicit Ruff rule set. Empirical formulas and Part C's consumed column
names are unchanged. Part C (#4) and current main (including #10's EDGE-moments
refactor) are now integrated into this branch. The review response and remaining
follow-ups are recorded in [docs_src/PR3_REVIEW.md](docs_src/PR3_REVIEW.md).
ChartBook registration and the larger estimator changes remain separate.

December 2 integrated-branch verification (including merged Part C and EDGE
moments): **183 passed, one WRDS-dependent test deselected**. Python `bidask`
2.1.0 and pinned Ruff 0.15.2 were supplied from a temporary validation directory,
so the Python package comparisons ran this time. This supersedes the earlier
local missing-package limitation; it does not imply a new empirical or R run.
See the review record for commands, environment details and the single existing
TAQ timedelta deprecation warning.

## Component outputs: schema version 3

Part B now supplies OHL, CHL, OHLC and CHLO for the existing baseline, raw,
boundary and gap variants. These are Python implementations of Table 1's
moment conditions. The pinned author `ohlc.R` is used only as a test oracle.
The implementation preserves each component's own computability, including
CHL when all opens are missing, and the author's separate available-case
expectations when some opens are missing. Final negative squared estimates
become zero; signed squared values and signed roots remain in the output.

`common_sample` still means EDGE/AR/CS/Roll. `common_sample_8` adds the four
components. Coverage/failure reports include all eight methods; the existing
four-method sensitivity comparisons and coverage curves keep their original
sample definitions. Table 3 rendering and TAQ matching are downstream work;
Table 2, simulations and the extension are unchanged.

December 6, 2026 local rebuild used the previously saved daily inputs, with
separate monthly outputs in an isolated worktree. No WRDS query or fresh price
download was needed. All **122 original columns match exactly** across
**1,711,915 rows**, including intermediate values, statuses, all four variants
and metadata. This is a backward-compatibility check, not a claim that the
original panel exactly reproduces the paper's matched sample.

| Baseline component | Available stock-months |
|---|---:|
| OHL | 1,694,253 |
| CHL | 1,692,856 |
| OHLC | 1,694,253 |
| CHLO | 1,691,266 |

Requiring all eight does not reduce the four-method sample in this saved run:
baseline **1,688,307**, raw **1,689,311**, boundary **1,693,080**, gap **1,657,059**.
Availability above is method-specific; it is not the common Table 3 sample.

The 24 new component tests cover hand-derived moments, 12 synthetic author-R
cases, missing opens, component-specific zero denominators, complete-data
agreement with Part A's moment series, gaps, boundary ownership, padding,
split adjustment, invalid factors, unavailable months and Parquet persistence.
Squared-moment comparisons use `atol=1e-14, rtol=1e-10`; signed-root comparisons
use `atol=1e-12, rtol=1e-10` away from numerical zero. A separate hand-derived
CHLO test checks the missing-open correction that a simple average of
demeaned per-period terms would lose.

Verification on the component branch:

- `pytest -m 'not wrds' -q`: **219 passed, one WRDS test deselected**. The
  existing TAQ timedelta deprecation warning remains. Ruff and diff checks pass.
- Full-panel validation: **1,711,915 rows, 344 months, no failures**, including
  all eight methods under all four variants.
- Live author-R comparison: **232 stock-months**, eight per year, before final
  zero truncation. Maximum absolute signed-root errors for OHL/CHL/OHLC/CHLO
  were respectively **5.22e-16 / 1.22e-15 / 5.00e-16 / 4.72e-16**. All eight
  methods passed `atol=1e-12, rtol=1e-10`. This fixed sample selects months
  available under the original four-method baseline; synthetic fixtures test
  additional failure/availability cases. It is not a full-panel R comparison.

Local execution used the existing `finm` Python 3.12.15, NumPy 2.5.3,
pandas 2.2.3 and pytest 9.1.1; `bidask` 2.1.0 and Ruff 0.15.2 came from the
existing temporary validation directory. This is not a reproduction of the
pinned project environment (NumPy 1.26.4 / pytest 8.3.3); dependency files were
not changed. Empirical Parquet/CSV/PDF outputs remain ignored and local.

## Update through December 2024: PR #27

The real-data `table3_update` run completed with **1,862,554 CRSP stock-months**
over **380 months**, May 1993–December 2024. All saved-panel checks passed,
including the eight methods under all four variants, with no missing or
unexpected months. This is the CRSP universe; the final four-method CRSP–TAQ
sample contains **1,023,119 stock-months**, including **148,536** in 2022–2024.

The run caught a stale validation rule that required 344 months. The corrected
validator derives the exact expected month-end keys from `CRSP_CORE_START` and
`CRSP_CORE_END`, rather than hard-coding a count. These now alias the rubric's
`START_DATE` and `END_DATE`; the effective dates remain May 1993–December 2024.
`PAPER_SAMPLE_END` remains December 2021. Regression tests exercise both
historical and update windows, substituted/wrong dates, missing months and the
production entry point using saved synthetic partitions.

The optional live author-R comparison was **not** rerun on the extended panel;
the 232-stock-month R results above belong to the earlier paper-window checks.
See [TABLE3_UPDATE.md](TABLE3_UPDATE.md#verified-real-data-execution) for the
real-data run, current regression checks and Table 3 results. No estimator
arithmetic, cleaning rules or sample definitions changed in this revision.
