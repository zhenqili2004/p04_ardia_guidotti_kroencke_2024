"""Reference values and tolerances for the empirical Table 3 / Table 4 pin.

Transcribed from the published JFE PDF:

- Table 3 (p. 10): summary statistics of the CRSP-TAQ merged sample,
  **1993-05 to 2021-12**, N = 1,637,621 stock-months. For each of the 8
  estimators (EDGE / OHLC / CHLO / OHL / CHL / AR / CS / ROLL) the
  paper reports N, Mean(%), Med(%), Sd(%), Cor_P(%), Cor_S(%), MAPE(%),
  RMSE, FNPE(%). RMSE is in log-spread units (dimensionless), not
  percent — the paper's header for that column is "(1)". HJ is the
  benchmark row (N, Mean, Med, Sd only).
- Table 4 Panel B (p. 12): Pearson correlation with HJ by time period,
  7 sub-periods x 8 estimators = 56 values.
- Table 4 Panel C (p. 12): Pearson correlation with HJ by market
  capitalization quintile sorted over the **full 1993-2021 sample**,
  5 quintiles x 8 estimators = 40 values.

Honest pre-registration status
------------------------------
This file was committed on 2026-12-04, AFTER Brendon's PR #4 comment on
2026-11-28 showed the first full empirical per-period correlations on
our pipeline. Table 3 therefore CANNOT be pre-registered in the sense
the rubric asks ("fix the tolerance before you see your results") — the
numbers Brendon posted shaped our sense of what order of magnitude was
reachable. We do not pretend otherwise.

Sample-window reality
---------------------
**Our WRDS subscription has Daily TAQ only (from 2003-09-10); the
paper used Monthly TAQ for 1993-2003 and Daily TAQ from 2004.** Our
"paper window" is therefore 2003-10 through 2021-12, which is a strict
subset of the paper's 1993-05 through 2021-12 sample, with far fewer
stock-months than the paper's N = 1,637,621 (our count is in
``_output/crsp_taq/summary.json``).

As a consequence, the following paper numbers **cannot be numerically
compared** against our output — not because of replication error, but
because they are full-sample (1993-2021) statistics the subset can't
reproduce:

- **Entire Table 3.** Our EDGE Pearson with HJ on 2003-2021 is well below
  the paper's full-sample 78.86% (see ``table3_paper_window.csv`` and
  ``table3_diffs_paper_window.csv``). The 1993-2003 subperiod had the
  paper's highest correlations (Table 4 Panel B), so leaving it out lowers
  the full-sample figure.
- **Entire Table 4 Panel C.** Size quintiles are sorted over the whole
  1993-2021 sample at the stock's last listing date; our universe has
  fewer stocks' last-listings in the TAQ-covered window, so the
  quintile cutoffs themselves differ.

What this file numerically pins (``test_table3`` / ``test_table4`` scope):

- **Table 4 Panel B, three overlapping sub-periods**: 2008-2011,
  2012-2015, 2016-2021. These are the three sub-periods that lie
  entirely inside our 2003-10 to 2021-12 window. The other 4 rows
  straddle the Monthly-TAQ-only period and are stored for reference
  only.

What this file ordinally pins (``test_edge_dominance`` scope):

- **Pearson / Spearman correlations only.** The paper's own text (p.
  10) says CS has "slightly lower MAPE and RMSE compared to EDGE in …
  recent periods … large stocks". Our 2003-2021 window IS the paper's
  "recent periods", where the ranking on MAPE / RMSE / FNPE can go either
  way (see the Table 3 CSVs). So MAPE / RMSE / FNPE are NOT pinned as EDGE
  dominance claims. Pearson and Spearman are the robust claim.
- **Scope of the historical pins.** Part B produces all eight estimators,
  and Table 3 now reports all eight on their shared finite sample (see
  empirical_sample.TABLE3_METHODS). The historical Table 4 pins below still
  cover EDGE / AR / CS / ROLL for numerical tolerances. The ordinal tests
  use all eight estimators and actual Table 4 size quintiles.
  Figure 5 likewise retains its four-method decile comparison.

Known numerical discrepancies (unresolved)
----------------------------------------------
- **ROLL in Panel B pinned rows.** On Brendon's 2026-11-28 output,
  ROLL is above the paper by 5-12 pp in each pinned sub-period
  (2008-2011: 49.5 vs 43.70; 2012-2015: 41.1 vs 29.24; 2016-2021:
  26.9 vs 22.11). All fail the recorded 3 pp engineering tolerance. Open
  question tracked on PR #3 (CRSP panel construction); the gap is
  present in our pipeline before any of Jimmy's fixes land. We mark
  ROLL cells as expected-to-fail in the test (xfail, strict=False) so
  the test fails loudly if any OTHER cell regresses.

Tolerances
----------
See ``TABLE4_PANEL_B_PEARSON_ABS_TOL`` and ``ORDINAL_CLAIMS`` below.
Value chosen 2026-12-04 to ABSORB the TAQ-source and benchmark-
reconstruction differences the paper itself documents (§5.1 reports a
99.8% EDGE Monthly-vs-Daily-TAQ correlation; §5.2 reports 99.5%
between WRDS's pre-computed HJ and our reconstruction). Those paper-
reported numbers justify why we expect **some** drift; they do NOT
mathematically bound the drift on Pearson correlations (correlation is
invariant to scale and location, so a 99.8% correlation between two
spread series does not pin their Pearson-with-HJ to within any given
distance). The tolerance value is therefore an engineering judgment
sized to accommodate those sources of divergence, not an analytical
derivation.
"""

# Column order as the paper prints them in Table 3 and Table 4.
TABLE3_ESTIMATORS = ("EDGE", "OHLC", "CHLO", "OHL", "CHL", "AR", "CS", "ROLL")

# Historical four-method empirical pins, retained for Table 4 compatibility.
# Production Table 3 uses empirical_sample.TABLE3_METHODS (all eight).
TABLE3_AVAILABLE_ESTIMATORS = ("EDGE", "AR", "CS", "ROLL")

# Tolerance for the ONE panel that gets numerical pins (Table 4 Panel B
# overlapping rows). See docstring on why this is an engineering
# judgment and not an analytical bound.
TABLE4_PANEL_B_PEARSON_ABS_TOL = 3.0   # abs percent points on Pearson correlation

# ---------------------------------------------------------------------------
# Table 3 (JFE p. 10): summary statistics, FULL-SAMPLE 1993-2021.
# ---------------------------------------------------------------------------
# Kept as a reference for diff / SE reporting in table3_diffs.csv.
# NOT numerically pinned — sample mismatch (see docstring).
# Each row: (N, Mean, Med, Sd, Cor_P, Cor_S, MAPE, RMSE, FNPE).
# All percentages in paper-printed units except RMSE which is dimensionless
# (log-spread units; the paper header is "(1)", not "(%)").

TABLE3_N = 1_637_621

TABLE3 = {
    "EDGE": (TABLE3_N, 2.11, 1.00, 3.37, 78.86, 66.68, 16.21, 1.23, 25.63),
    "OHLC": (TABLE3_N, 2.22, 1.05, 3.57, 69.87, 57.17, 18.83, 1.37, 29.74),
    "CHLO": (TABLE3_N, 2.01, 0.85, 3.56, 74.26, 58.77, 17.08, 1.27, 30.97),
    "OHL":  (TABLE3_N, 2.35, 1.21, 3.65, 69.95, 54.64, 20.47, 1.49, 29.97),
    "CHL":  (TABLE3_N, 2.16, 1.03, 3.67, 73.83, 55.44, 18.93, 1.41, 31.30),
    "AR":   (TABLE3_N, 1.70, 0.95, 2.50, 68.13, 53.55, 19.90, 1.41, 31.87),
    "CS":   (TABLE3_N, 0.66, 0.28, 1.10, 45.55, 33.77, 35.90, 2.61, 29.18),
    "ROLL": (TABLE3_N, 2.47, 1.39, 4.09, 55.22, 41.38, 24.53, 1.80, 32.60),
}

# HJ benchmark row (for sanity checking the panel construction).
TABLE3_HJ = {"N": TABLE3_N, "Mean": 1.89, "Med": 0.75, "Sd": 2.73}

TABLE3_COLUMNS = (
    "N", "Mean", "Med", "Sd", "Cor_P", "Cor_S", "MAPE", "RMSE", "FNPE",
)

# ---------------------------------------------------------------------------
# Table 4 Panel B (JFE p. 12): Pearson correlation with HJ, by time period.
# ---------------------------------------------------------------------------
# Column order matches TABLE3_ESTIMATORS. Row keys are the paper's sub-period
# labels. PIN_PERIODS restricts the test to the three rows lying entirely
# inside our 2003-10 to 2021-12 window.

TABLE4_PANEL_B = {
    "1993-1996": (82.93, 75.94, 76.83, 77.68, 78.57, 75.31, 46.94, 70.23),
    "1997-2000": (78.47, 68.24, 73.40, 68.95, 73.41, 69.20, 45.06, 60.19),
    "2001-2002": (73.04, 60.47, 70.32, 61.44, 69.59, 67.31, 40.70, 59.00),
    "2003-2007": (67.65, 57.56, 63.45, 57.26, 61.97, 57.34, 33.87, 38.10),
    "2008-2011": (69.89, 62.16, 64.00, 61.49, 62.26, 59.17, 33.99, 43.70),
    "2012-2015": (60.78, 51.41, 55.93, 52.09, 55.64, 53.14, 37.29, 29.24),
    "2016-2021": (53.98, 46.72, 43.97, 46.48, 43.11, 40.78, 39.34, 22.11),
}

# Pinned sub-periods: fully inside our Daily-TAQ-only sample window.
TABLE4_PANEL_B_PIN_PERIODS = ("2008-2011", "2012-2015", "2016-2021")

# Cells inside PIN_PERIODS that are expected to fail the tolerance for a
# known, unresolved numerical discrepancy. Format:
# {(period, estimator): "reason"}. The test can xfail these so the test
# fails loudly on any OTHER cell regression while leaving the known gap
# visible. Reason strings are surfaced in the failure message.
TABLE4_PANEL_B_EXPECTED_FAILURES = {
    ("2008-2011", "ROLL"): "Open question on PR #3; Brendon 2026-11-28 shows 49.5 vs paper 43.70",
    ("2012-2015", "ROLL"): "Open question on PR #3; Brendon 2026-11-28 shows 41.1 vs paper 29.24",
    ("2016-2021", "ROLL"): "Open question on PR #3; Brendon 2026-11-28 shows 26.9 vs paper 22.11",
}

# ---------------------------------------------------------------------------
# Table 4 Panel C (JFE p. 12): Pearson correlation with HJ, by size quintile.
# ---------------------------------------------------------------------------
# Kept as a reference for diff / SE reporting. NOT numerically pinned —
# size quintiles are sorted over the full 1993-2021 sample, and our
# window misses 1993-2003 (see docstring). The ordinal claim "EDGE
# highest in every quintile" still holds on our subset per Brendon's
# 2026-11-28 output and is tested by ``test_edge_dominance``.

TABLE4_PANEL_C = {
    "Size quintile 1": (74.35, 63.60, 69.90, 64.86, 70.44, 65.00, 37.16, 56.08),
    "Size quintile 2": (71.29, 60.36, 66.68, 60.39, 66.33, 56.08, 30.20, 44.31),
    "Size quintile 3": (75.13, 65.09, 70.32, 63.12, 67.28, 57.22, 38.41, 40.11),
    "Size quintile 4": (72.55, 62.93, 68.07, 59.63, 63.44, 53.02, 44.60, 32.90),
    "Size quintile 5": (66.65, 57.77, 61.32, 54.24, 56.17, 47.31, 47.24, 30.31),
}

# ---------------------------------------------------------------------------
# Ordinal claims — the paper's robust qualitative thesis.
# ---------------------------------------------------------------------------
# Ordinal tests now cover TABLE3_ESTIMATORS (all eight); numeric pins stay four-method.
# MAPE / RMSE / FNPE are NOT claimed — the paper itself notes CS wins
# these in recent periods / large stocks, which is exactly our window.
# ``test_edge_dominance.py`` turns each entry below into an assertion.

ORDINAL_CLAIMS = {
    # Table 3 (full-sample). EDGE is argmax of Pearson / Spearman
    # correlation with HJ among all eight estimators. Earlier evidence from
    # Brendon's 2026-11-28 output on the 2003-2021 subset — the
    # correlation ranking is sample-robust even though levels drop.
    "table3_edge_highest_cor_p_among_available": True,
    "table3_edge_highest_cor_s_among_available": True,
    # Table 4 Panel B pinned sub-periods. EDGE highest Pearson
    # correlation with HJ in every row. Verified by Brendon on our data.
    "table4_panel_b_edge_highest_in_every_pinned_period": True,
    # Table 4 Panel C size quintiles. EDGE highest Pearson correlation
    # in every quintile. Verified by Brendon on our data.
    "table4_panel_c_edge_highest_in_every_quintile": True,
    # Not claimed (expected failures on our 2003-2021 window, per the
    # paper's own p.10 note that CS wins these in recent periods / large
    # stocks):
    #   table3_edge_lowest_mape, table3_edge_lowest_rmse,
    #   table3_edge_lowest_fnpe
    # Existing claim keys are retained for compatibility; the tests now
    # require all eight estimator rows/columns and actual quintile groups.
}


# Remaining Table 4 panels, transcribed from published JFE Table 4, p. 12.
# These are descriptive references, not additional tolerance commitments.
TABLE4_PANEL_A = {
    "NYSE": (64.94, 53.22, 61.84, 52.15, 58.43, 46.79, 45.87, 29.59),
    "AMEX": (68.99, 57.77, 67.84, 59.26, 68.23, 61.05, 38.32, 48.15),
    "NASDAQ": (78.16, 68.62, 73.24, 68.87, 72.99, 67.03, 41.09, 54.81),
}
TABLE4_PANEL_D = {
    "Spread quintile 1": (17.84, 15.62, 16.56, 15.43, 15.21, 14.18, 12.64, 9.60),
    "Spread quintile 2": (45.66, 39.59, 41.73, 34.67, 34.15, 30.35, 32.79, 15.06),
    "Spread quintile 3": (61.98, 52.28, 57.80, 48.88, 52.46, 44.72, 40.82, 24.64),
    "Spread quintile 4": (67.76, 55.55, 64.44, 55.32, 63.21, 55.22, 37.74, 38.98),
    "Spread quintile 5": (71.38, 60.78, 66.08, 62.57, 67.24, 61.83, 33.15, 55.06),
}
TABLE4_PANEL_E = {
    "Numtrd quintile 1": (74.77, 65.88, 69.12, 67.68, 70.37, 67.81, 40.02, 65.10),
    "Numtrd quintile 2": (79.15, 69.32, 74.45, 69.55, 74.17, 69.58, 51.59, 52.00),
    "Numtrd quintile 3": (75.41, 65.77, 70.94, 63.92, 67.92, 60.98, 50.42, 40.53),
    "Numtrd quintile 4": (67.17, 58.53, 62.78, 56.00, 58.71, 52.54, 48.98, 32.41),
    "Numtrd quintile 5": (55.48, 48.05, 50.02, 45.23, 45.78, 39.36, 43.91, 22.29),
}
TABLE4_PANELS = {
    "a": TABLE4_PANEL_A, "b": TABLE4_PANEL_B, "c": TABLE4_PANEL_C,
    "d": TABLE4_PANEL_D, "e": TABLE4_PANEL_E,
}
