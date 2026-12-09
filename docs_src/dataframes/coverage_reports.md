# Parts B and C: coverage reports

Three monthly series that show how much data survives each stage. They are
validation output, not inputs to the estimates.

**CRSP input coverage** (`_output/crsp_daily/monthly_coverage.csv`, chart
`coverage.pdf`). Built by `src/report_crsp_coverage.py` (`doit crsp_coverage`)
from Part B's `stock_month_coverage.parquet`. Indexed by month over the analysis
window.

| column | meaning |
|---|---|
| `sample_stocks` | securities with at least one sample-eligible day |
| `hlc_stocks` | securities with at least one valid high-low-close day |
| `ohlc_stocks` | securities with at least one valid OHLC day |
| `ohlc_fraction` | `ohlc_stocks / sample_stocks` |

**Monthly estimator availability** (`_output/crsp_monthly/monthly_coverage.csv`,
chart `estimator_coverage.pdf`). Built by `src/report_crsp_monthly.py`
(`doit crsp_monthly_report`) from the monthly estimates. One row per month and
variant.

| column | meaning |
|---|---|
| `month`, `variant` | calendar month-end; estimator variant (see *Part B: monthly spread estimates*) |
| `eligible` | stock-months with at least one sample-eligible day |
| `common`, `common_8` | of those, stock-months with all four, and all eight, estimators available |
| `lost_to_components` | stock-months with all four core estimators but not all eight |

**TAQ benchmark coverage** (`_output/taq/coverage_by_month.csv`, chart
`coverage.pdf`). Built by `src/report_taq_validation.py` (`doit taq_validation`)
from Part B's monthly estimates and the HJ benchmark. Indexed by month over the
benchmark window.

| column | meaning |
|---|---|
| `crsp` | Part B common-sample stock-months |
| `with_hj` | of those, stock-months with a finite TAQ benchmark |
| `share` | `with_hj / crsp` (a fraction) |
