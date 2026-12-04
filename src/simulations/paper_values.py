"""Pre-registered reference values and tolerances for Table 2 reproduction.

Table 2 of Ardia, Guidotti & Kroencke (2024, JFE 161, 103916, p. 8),
"Monthly estimates from simulated daily prices". Each cell is the mean and
standard deviation (in percent) of monthly spread estimates across 10,000
simulated months of 21 daily bars with 390 trades per day. The fundamental
price follows a geometric Brownian motion with 3% daily volatility; each
tick is a buy or a sell with equal probability; trade prices equal the
efficient price times ``(1 +/- S/2)``. Open and close prices are the
first and last observed trades of the day; high and low are the max/min.
CS includes the overnight adjustment (JFE Section 4).

This file is data only -- no pipeline imports -- so it can be committed
and diffed independently of the code that reproduces the values. It is
the pre-registration for ``src/simulations/table2.py``: the thresholds
are fixed before any run, as the project rubric asks.

Source
------
Values transcribed from the published JFE PDF, Table 2 (p. 8). Panel A is
"Frequent Trading" (prob = 1); Panel B is "Infrequent Trading"
(prob = 0.01). Column order matches the paper.

Tolerance
---------
``MEAN_ABS_TOL = 0.001`` means our mean must be within 0.1 percentage
points (10 bps) of the paper's value. At the paper's 10,000 trials this
is several standard errors for every cell (the largest sds in the table
are ~2.6%, so the per-mean SE is at most 0.026%; most cells have SE
below 0.01%). This leaves room for seed variation and small differences
in random number generation between R and NumPy.

``SD_REL_TOL = 0.25`` means our sd must be within 25% of the paper's sd.
This loose relative bound accommodates both small-sample variability in
the sample standard deviation itself (its own SE is roughly ``sd /
sqrt(2n)`` or ~1% at 10,000 trials) and small convention differences
that affect the distribution's tails.

``MEAN_ABS_TOL_FAST`` and ``SD_REL_TOL_FAST`` apply to the pytest run,
which uses fewer trials (``TRIALS_FAST = 2_000``) for CI time budget.
The looser bounds reflect the larger per-mean SE (about 2.2x) and the
larger per-sd SE (about 2.2x) at that sample size.
"""

# Column order as the paper prints them, left to right.
TABLE2_ESTIMATORS = ("EDGE", "OHLC", "CHLO", "OHL", "CHL", "AR", "CS", "Roll")

# Simulation design that reproduces Table 2.
PANEL_A_PROB = 1.0        # Frequent Trading
PANEL_B_PROB = 0.01       # Infrequent Trading
DAYS_PER_MONTH = 21       # 21 trading days per month
TICKS_PER_DAY = 390       # One per minute of a NYSE session
DAILY_VOLATILITY = 0.03   # 3% per day; per-tick sigma = 3% / sqrt(390)
SPREADS = (0.005, 0.01, 0.03, 0.05, 0.08)  # columns S in the paper

# Trial counts.
TRIALS_FULL = 10_000      # The paper's number, ~10 min on the finm env.
TRIALS_DEFAULT = 1_000    # CI-friendly scale, ~1 min.
TRIALS_FAST = 2_000       # For pytest -m slow; 2x the default, half the full.

# Pre-registered tolerances (fixed before any run was executed).
MEAN_ABS_TOL = 0.001      # 10 bps on the spread scale, for TRIALS_FULL.
SD_REL_TOL = 0.25         # 25% relative, for TRIALS_FULL.
MEAN_ABS_TOL_FAST = 0.002 # 20 bps for TRIALS_FAST, as agreed in the PR plan.
SD_REL_TOL_FAST = 0.35    # 35% relative at TRIALS_FAST; roughly sqrt(5x) more
                           # noise than the FULL tolerance would allow.

# Values are {spread in proportion (not percent): {estimator name: (mean, sd)}}
# with mean and sd in percent, matching the printed table. Panel A first,
# Panel B second.

TABLE2_PANEL_A = {
    0.005: {
        "EDGE": (0.44, 0.33),
        "OHLC": (0.46, 0.40),
        "CHLO": (0.46, 0.39),
        "OHL":  (0.79, 0.79),
        "CHL":  (0.79, 0.79),
        "AR":   (0.70, 0.77),
        "CS":   (0.60, 0.49),
        "Roll": (1.44, 1.43),
    },
    0.01: {
        "EDGE": (0.90, 0.42),
        "OHLC": (0.88, 0.55),
        "CHLO": (0.88, 0.55),
        "OHL":  (1.03, 0.86),
        "CHL":  (1.03, 0.86),
        "AR":   (0.95, 0.85),
        "CS":   (1.03, 0.58),
        "Roll": (1.59, 1.49),
    },
    0.03: {
        "EDGE": (2.88, 0.41),
        "OHLC": (2.87, 0.69),
        "CHLO": (2.88, 0.69),
        "OHL":  (2.92, 0.73),
        "CHL":  (2.93, 0.72),
        "AR":   (2.92, 0.70),
        "CS":   (2.93, 0.61),
        "Roll": (2.95, 1.83),
    },
    0.05: {
        "EDGE": (4.87, 0.42),
        "OHLC": (4.86, 0.81),
        "CHLO": (4.87, 0.81),
        "OHL":  (4.92, 0.62),
        "CHL":  (4.93, 0.62),
        "AR":   (4.97, 0.58),
        "CS":   (4.90, 0.61),
        "Roll": (4.90, 2.14),
    },
    0.08: {
        "EDGE": (7.84, 0.45),
        "OHLC": (7.78, 1.11),
        "CHLO": (7.79, 1.10),
        "OHL":  (7.88, 0.64),
        "CHL":  (7.89, 0.64),
        "AR":   (7.99, 0.54),
        "CS":   (7.86, 0.62),
        "Roll": (7.93, 2.63),
    },
}

TABLE2_PANEL_B = {
    0.005: {
        "EDGE": (0.71, 0.75),
        "OHLC": (0.77, 0.87),
        "CHLO": (0.79, 0.88),
        "OHL":  (0.89, 0.96),
        "CHL":  (0.91, 0.97),
        "AR":   (0.65, 0.73),
        "CS":   (0.02, 0.07),
        "Roll": (1.44, 1.42),
    },
    0.01: {
        "EDGE": (0.95, 0.83),
        "OHLC": (0.99, 0.97),
        "CHLO": (0.99, 0.96),
        "OHL":  (1.11, 1.03),
        "CHL":  (1.10, 1.04),
        "AR":   (0.81, 0.80),
        "CS":   (0.04, 0.10),
        "Roll": (1.56, 1.47),
    },
    0.03: {
        "EDGE": (2.89, 0.83),
        "OHLC": (2.76, 1.23),
        "CHLO": (2.76, 1.23),
        "OHL":  (2.86, 1.20),
        "CHL":  (2.86, 1.19),
        "AR":   (2.26, 0.92),
        "CS":   (0.35, 0.36),
        "Roll": (2.89, 1.82),
    },
    0.05: {
        "EDGE": (5.02, 0.81),
        "OHLC": (4.89, 1.32),
        "CHLO": (4.92, 1.33),
        "OHL":  (5.01, 1.13),
        "CHL":  (5.04, 1.13),
        "AR":   (4.04, 0.85),
        "CS":   (1.17, 0.62),
        "Roll": (4.83, 2.12),
    },
    0.08: {
        "EDGE": (8.19, 0.96),
        "OHLC": (8.10, 1.59),
        "CHLO": (8.06, 1.62),
        "OHL":  (8.23, 1.24),
        "CHL":  (8.20, 1.26),
        "AR":   (6.59, 0.94),
        "CS":   (2.66, 0.96),
        "Roll": (7.71, 2.65),
    },
}
