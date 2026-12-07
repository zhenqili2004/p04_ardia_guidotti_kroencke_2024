"""
Bid-ask spread estimators from OHLC prices.

Implementations of EDGE (Ardia, Guidotti & Kroencke 2024), Roll (1984),
Corwin & Schultz (2012) and Abdi & Ranaldo (2017) from their paper
equations. The installed `bidask` package is used as an independent
numerical oracle in the test suite.

`edge_moments` exposes EDGE's per-bar moment conditions (x1, x2 and the four
DGE building blocks); `edge()` is computed from it.
"""

from .abdi_ranaldo import abdi_ranaldo
from .corwin_schultz import corwin_schultz
from .edge import edge, paper_spread
from .edge_expanding import edge_expanding
from .edge_moments import EdgeMoments, edge_moments
from .edge_rolling import edge_rolling
from .roll import roll

__all__ = [
    "edge",
    "edge_moments",
    "EdgeMoments",
    "edge_rolling",
    "edge_expanding",
    "paper_spread",
    "roll",
    "corwin_schultz",
    "abdi_ranaldo",
]
