"""
Extension: EDGE under violated assumptions, and order-flow autocorrelation
from OHLC prices alone.

The public API is the diagnostics built on EDGE's two moment conditions
(see `extension.diagnostics` for the method and its limits):

    from extension import edge_diagnostics
    d = edge_diagnostics(df.Open, df.High, df.Low, df.Close)
    d.rho_hat, d.rho_hat_se, d.spread, d.spread_x1, d.reliable

The README's Extension section records the agreed scope.
"""

from .diagnostics import (
    EdgeDiagnostics,
    edge_diagnostics,
    newey_west_se,
    overid_z,
    rho_hat,
    spread_x1,
)

__all__ = [
    "EdgeDiagnostics",
    "edge_diagnostics",
    "newey_west_se",
    "overid_z",
    "rho_hat",
    "spread_x1",
]
