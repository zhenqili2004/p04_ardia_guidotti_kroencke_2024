"""
Reference values copied from Ardia, Guidotti & Kroencke (2024, JFE 161,
103916), for the extension's consistency check. Data only: this module
imports nothing from the pipeline.

Table 2 ("Monthly estimates from simulated daily prices", p. 8), Panel A
("Frequent Trading": every minute of the 390 trades; one month of 21 daily
bars; daily volatility 3%; 10,000 simulations). Means and standard
deviations of the monthly spread estimates, in percent, for the two spreads
that the extension's `e1p` design uses. Table 2 reports means and standard
deviations only; it does not report the fraction of non-positive estimates.

Only these two rows are copied, because `e1p` (src/extension/experiments.py)
simulates only S = 1% and S = 3%. Replicating Table 2 as a whole is the
replication task's (Task A2), not the extension's.
"""

# Column order as printed in Table 2.
TABLE2_ESTIMATORS = ("EDGE", "OHLC", "CHLO", "OHL", "CHL", "AR", "CS", "Roll")

# {spread in percent: {estimator: (mean, sd)}}, both in percent.
TABLE2_PANEL_A = {
    1.0: {
        "EDGE": (0.90, 0.42),
        "OHLC": (0.88, 0.55),
        "CHLO": (0.88, 0.55),
        "OHL": (1.03, 0.86),
        "CHL": (1.03, 0.86),
        "AR": (0.95, 0.85),
        "CS": (1.03, 0.58),
        "Roll": (1.59, 1.49),
    },
    3.0: {
        "EDGE": (2.88, 0.41),
        "OHLC": (2.87, 0.69),
        "CHLO": (2.88, 0.69),
        "OHL": (2.92, 0.73),
        "CHL": (2.93, 0.72),
        "AR": (2.92, 0.70),
        "CS": (2.93, 0.61),
        "Roll": (2.95, 1.83),
    },
}

TABLE2_N_SIMULATIONS = 10_000
