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
``MEAN_ABS_TOL = 0.002`` means our mean must be within 0.2 percentage
points (20 bps) of the paper's value. This is sized for the CI run
(``TRIALS_DEFAULT = 2_000`` months per cell). The per-mean SE scales
as ``sd / sqrt(n_trials)``. For EDGE at Panel A S=1% (sd ~ 0.42%), the
SE at 2,000 trials is about 0.009% = 1 bp, so 20 bps is ~20 SE and the
test will catch convention bugs cleanly. For Roll at Panel B S=1%
(sd ~ 1.47%), the SE is about 3 bps and 20 bps is ~6 SE — still safe
but closer. These margins (6 to 60 SE across cells) are wider than the
rubric needs but keep the test deterministic across minor seed /
platform differences.

``SD_REL_TOL = 0.35`` means our sd must be within 35% of the paper's
sd. The sample standard deviation itself has SE roughly ``sd /
sqrt(2 n_trials)`` ~ 1.6% at 2,000 trials, so 35% is about 20 SE.

The numbers were fixed in ``cf4f2bf`` before any Monte Carlo was run.
The one post-hoc adjustment was the ``_CS_OVERNIGHT_FOLLOW_UP`` xfail
set in ``test_table2.py``, introduced for the known CS overnight bug
and removed in the same PR that fixed the bug (``corwin_schultz.py``
log-space shift). PR #13 review on the EDGE Panel A cells at S=1% and
3% did see the ballpark before ``cf4f2bf``, so those tolerances are not
fully blind.

Running the paper's full 10,000 trials via ``python
src/simulations/table2.py --full`` leaves these tolerances comfortably
slack (per-mean SE falls to ~0.5 bp for the easier cells); re-running
Jimmy's SE audit after a tolerance tightening is a nice-to-have, not a
rubric requirement.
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
TRIALS_DEFAULT = 2_000    # Shared by task_table2, pytest, and the report
                          # (so the tested numbers equal the reported ones).
                          # ~40 s on the finm env.

# Pre-registered tolerances (fixed in cf4f2bf, before any run was executed).
MEAN_ABS_TOL = 0.002      # 20 bps on the spread scale.
SD_REL_TOL = 0.35         # 35% relative.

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
