# PR #3 review revision

Rechecked December 2, 2026. This records the changes addressing reviews by
jjzhang98, zhenqili2004 and Brendon-Wang. The PR description and response comment
are maintained on [PR #3](https://github.com/zhenqili2004/p04_ardia_guidotti_kroencke_2024/pull/3).

## Addressed requests

| Request | Change / verification |
|---|---|
| File-based task dependencies | Removed five Part B `task_dep` entries; the monthly report now explicitly depends on `crsp_monthly/validation.json`. A new test exercises the actual task definitions with temporary placeholder outputs, checking ordering, cached reruns and validation invalidation without WRDS. |
| CI on every push and PR | Integrated main's merged #2; `tests.yml` retains `on: [push, pull_request]`. No force-push or history rewrite. |
| Published-paper citations | Data and estimator guides and the batch module cite JFE §3.2, Eq. (26), §5.1 and §5.4–5.5. SSRN numbering is separately labeled. |
| PR description / shared files | Description follows What and why, How to verify, shared-file acknowledgment and checklist sections. Owner acknowledgment is requested, not assumed. |
| FNPE naming | Guides distinguish strictly-negative intermediates from non-positive final estimates. `zero_fraction_of_available` uses each method's available sample, not the paper's matched common-sample denominator. |
| Direct driver / Windows credentials | Explicit `psycopg2-binary>=2.9,<2.10` in both environment specifications; Windows and `PGPASSFILE` paths documented. Username fallback still reads only `~/.pgpass`, so other setups should set `WRDS_USERNAME`. Authentication behavior is unchanged. |
| Roll discrepancy | Documents sample covariance normalization from pinned R code, final truncation from the paper, and the unresolved empirical month-boundary rule. No tuning to match aggregate statistics. |
| Stale Part C status | PR #4 is merged into this branch. Guides link to `TAQ_BENCHMARK.md` and distinguish teammate-reported empirical results from our own checks. |
| Ruff findings | Integrated #7's explicit rule set and checked with pinned Ruff 0.15.2. |

## Integrated work and remaining follow-ups

The remote Part B branch had advanced to `6dda4d4` (merge of Part C #4).
That work and main through `7b3191f` were merged locally without conflicts.
Main includes #5's environment fixes, #8's credential instructions, and #10's
EDGE-moments refactor. Part C's files and consumed column interfaces are preserved.

- **#11** remains open against this branch for Part C's yearly link-agreement
  denominator and TAQ cache fixes. The CSV currently divides by all matches,
  while the JSON divides by matches covered by the WRDS link. This revision
  does not claim that separate fix is included; it should land before the
  combined panel/benchmark work merges to main.
- **#13** remains open for Part A's scalar/simulation conventions and independent
  reference tests. Review the actual CS overnight handling before claiming
  complete scalar/batch equivalence. Independent derivation remains a separate
  course requirement.
- OHL/CHL/OHLC/CHLO monthly columns and ChartBook registration remain agreed
  follow-ups; neither is silently added in this review revision.
- Root guide links are retained. This review record lives under `docs_src/`.

## Verification actually run

On the integrated branch, Python 3.12 in the existing `finm` environment:

```bash
python -m pytest -m "not wrds" src/ -q
# 183 passed, 1 deselected (WRDS-dependent), 1 warning

python -m doit list
# Part B and integrated Part C tasks discovered successfully.

python -m ruff check .
# All checks passed with Ruff 0.15.2.

python -m ruff format --check dodo.py src/estimators/monthly_batch.py src/tests/test_crsp_task_graph.py
# 3 files already formatted.
```

For this run, `bidask==2.1.0` and `ruff==0.15.2` were installed without their
dependencies into `/tmp/finm32800-pr3-validation`, then selected via `PYTHONPATH`.
This leaves the existing Conda environment unchanged and allows the Python
reference tests to run instead of being skipped. The focused Part B suite
contains 25 tests, all included in the successful full run.

The single warning is an existing NumPy timedelta deprecation in Part C's
TAQ-master-gap test. It is not a test failure. The environment was not rebuilt
from scratch; test counts from the December 1 run (74 passed, one skipped)
are superseded by this integrated, reference-enabled run.

Monthly estimator executable code is unchanged from the original Part B PR;
only its citation docstring changed. Existing raw/clean/monthly data were not
modified. No WRDS pull, full empirical rebuild, R comparison or simulations
were rerun. The earlier 232-month author-R comparison remains historical
validation, not a new check of this revision. The source-docstring change does
invalidate the monthly cache fingerprint on its next normal pipeline run.

CI and reviewer approvals are external checks after publication; this record
does not assert their outcome. No review thread is marked resolved on behalf
of its author.
