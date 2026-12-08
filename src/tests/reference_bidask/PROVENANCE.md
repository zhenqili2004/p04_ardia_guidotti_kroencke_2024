# Pinned author reference code

Source: https://github.com/eguidotti/bidask/tree/1caba55d63ebab6c855536be51c43bdfc48d2dec/r/R

Commit: `1caba55d63ebab6c855536be51c43bdfc48d2dec`. Retrieved November 24, 2026 through the GitHub connector.
R source files are unmodified snapshots; upstream MIT license is included.
These files are test oracles only, not the production implementation and not
the paper-specific Dataverse empirical scripts. Tests run with R/data.table
when present; the generated numeric fixture allows offline tests without R.

`ohlc.R` is the unmodified component-estimator source at the same pinned commit,
retrieved December 6, 2026 through the GitHub connector.
`generate_component_fixture.R` applies it to the existing synthetic
`monthly_inputs.csv` and writes `component_expected.csv` (signed roots before
final zero truncation). Regenerate from the repository root with
`Rscript src/tests/reference_bidask/generate_component_fixture.R`.
This covers partially/all-missing opens, flat prices, short samples and gaps
between price ranges. No CRSP data are stored in these fixtures.
