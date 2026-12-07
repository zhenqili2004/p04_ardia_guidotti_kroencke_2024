"""
Bid-ask spread estimators from OHLC prices.

The upstream functions are reproduced here (see individual module headers for
the exact upstream commit) so that our own tests can treat the installed
`bidask` package as an independent oracle: this package contains our own
implementation; `bidask` is what we test against.

Competitor estimators (Roll 1984; Corwin & Schultz 2012; Abdi & Ranaldo 2017)
are not in the bidask package and are to be added as sibling modules.

`edge_moments` exposes EDGE's per-bar moment conditions (x1, x2 and the four
DGE building blocks); `edge()` is computed from it.

`edge_paper()` is a second EDGE implementation, written from the paper's
equations without reference to the bidask source and tested against the
`bidask` package; it returns the same quantity as `edge()`.
"""

from .abdi_ranaldo import abdi_ranaldo
from .corwin_schultz import corwin_schultz
from .edge import edge, paper_spread
from .edge_expanding import edge_expanding
from .edge_moments import EdgeMoments, edge_moments
from .edge_paper import edge_paper
from .edge_rolling import edge_rolling
from .roll import roll

__all__ = [
    "edge",
    "edge_moments",
    "EdgeMoments",
    "edge_paper",
    "edge_rolling",
    "edge_expanding",
    "paper_spread",
    "roll",
    "corwin_schultz",
    "abdi_ranaldo",
]
