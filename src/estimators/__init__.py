"""
Bid-ask spread estimators from OHLC prices.

EDGE (`edge`, `edge_moments`, `edge_rolling`, `edge_expanding`) is computed
from the equations of Ardia, Guidotti & Kroencke (2024). Its first version
was ported from the bidask package (7817065, credited in 8fbdb9b); it has
since been rewritten from the paper, and the installed `bidask` package is
the independent oracle our tests compare against: this package contains our
own implementation; `bidask` is what we test against.

Competitor estimators (Roll 1984; Corwin & Schultz 2012; Abdi & Ranaldo 2017)
are not in the bidask package and are to be added as sibling modules.

`edge_moments` exposes EDGE's per-bar moment conditions (x1, x2 and the four
DGE building blocks); `edge()` is computed from it.
"""

from .abdi_ranaldo import abdi_ranaldo
from .corwin_schultz import corwin_schultz
from .edge import edge, paper_spread
from .edge_expanding import edge_expanding
from .edge_moments import EdgeMoments, edge_moments
from .edge_rolling import edge_rolling
from .gmm_identity import gmm_identity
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
    "gmm_identity",
]
