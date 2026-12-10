# Report source and validation

Build with `uv run --locked doit replication_report`. The default pipeline also
includes this task. The master is `replication_report.tex`; the PDF is
`_output/report/replication_report.pdf`, or `$OUTPUT_DIR/report/replication_report.pdf`
with an override. This is the path documented by PR #38. A working installation
of `latexmk` and `pdflatex` is required in addition to the locked Python environment.

`src/build_replication_report.py` stages the sections and generated evidence in
`OUTPUT_DIR/report`. `report_inputs()` is shared with the doit dependency list;
generated inputs, captions, source sections, reference constants and formatting
helpers are dependencies. `report_io.escape_latex` and `write_latex_caption`
are the shared helpers introduced by PR #38. The report-specific caption layer
typesets known mathematical expressions after safely escaping the surrounding text.

## Authoritative paper

Use the supplied **JFE version**, *Journal of Financial Economics* 161 (2024),
103916, DOI https://doi.org/10.1016/j.jfineco.2024.103916, rather than the working paper.
The local source is `../JFE.pdf` relative to the repository root.
It is not redistributed in Git.
SHA-256: `19dae7875bd80572d2c2b26a042fd7ea73ffd1fb9c476d37bb448896d82e7f86`.

The supplied PDF was checked against the existing reference constants:

| JFE exhibit | Printed page | Reference source | Numeric cells checked |
|---|---:|---|---:|
| Table 2, means and standard deviations | 8 | `src/simulations/paper_values.py` | 160 |
| Table 3, including the HJ row | 10 | `src/simulations/paper_values_empirical.py` | 76 |
| Table 4, all five panels | 12 | `src/simulations/paper_values_empirical.py` | 200 |

All checked cells match; no benchmark or tolerance was changed. Section 5.1
(p. 9) reports matching **stocks**, whereas our TAQ coverage statistic counts
eligible **stock-months**. The report distinguishes these denominators.
The supplied JFE PDF refers to Internet Appendix I.4 but does not contain it;
the log-error-definition reconciliation remains unresolved.

## Comparisons and reproducibility scope

The compact Table 2 comparison uses the second configured spread (currently
1%) for every estimator and both trading panels. It is selected independently
of fit. The accompanying maximum-error summary covers all available cells.
The Table 3 comparison shows all eight estimators on Pearson correlation,
Spearman correlation, log MAPE and log RMSE, using the saved paper-window
difference CSV. Absolute differences are in printed units; relative differences
are `100 * abs(ours - paper) / abs(paper)`, undefined if the reference is zero.
Sample-window differences and unresolved log-error conventions preclude
interpreting the Table 3 gaps as matched-sample replication errors.

The clean-clone end-to-end rerun is complete for commit `a588753`: the full
pipeline succeeded and the unchanged second invocation skipped every task.
[The validation record](CLEAN_CLONE_VALIDATION.md) identifies the tested
revision, actual timing and storage, extracted evidence and known expected
failures. The conclusion states this revision-specific result; it does not
claim that subsequent notebook/site changes were in that run. A cached build
of an edited report is a separate compilation check, not another clean-clone
validation.
