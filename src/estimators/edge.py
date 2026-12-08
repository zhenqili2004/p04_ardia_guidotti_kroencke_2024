"""
EDGE: Efficient Discrete Generalized Estimator of bid-ask spreads.

``edge()`` is a thin wrapper around ``edge_moments()``, which computes EDGE
from the equations of Ardia, Guidotti & Kroencke (2024); it returns
``sqrt(|s2|)`` (``sign=False``) or ``sign(s2) * sqrt(|s2|)`` (``sign=True``),
the same two conventions as the bidask package and as ``edge_rolling`` and
``edge_expanding``.

For the Ardia-Guidotti-Kroencke (2024) paper's final-estimate convention
(Eq. 26, "the square root of the final estimate, with negative estimates
set to zero"), call ``paper_spread(edge(..., sign=True))`` instead. See
``paper_spread`` below. The paper's §3.2 notes that ``sqrt(|s2|)`` (the
bidask default) is a consistent alternative and is chosen for the paper
"only for comparability with prior studies"; this module exposes both
conventions and lets each caller decide.

Provenance: first ported from bidask (https://github.com/eguidotti/bidask;
7817065, credited in 8fbdb9b). EDGE is now computed from the paper's
equations in edge_moments.py, and the installed bidask package is the test
oracle (agreement within 1e-10). bidask is (c) 2024 Emanuele Guidotti, MIT
License; see LICENSE-bidask.txt in this folder.
"""

from typing import Any

import numpy as np

from .edge_moments import edge_moments

# `_Vec` is intentionally `Any`: the function accepts anything array-like at
# runtime (numpy ndarray, pandas Series, list, tuple, ExtensionArray, ...)
# and immediately coerces via `np.asarray`. Expressing this precisely with
# numpy's ArrayLike / pandas-stubs' Series unions ends up chasing pandas
# internal types (ExtensionArray, Categorical) that stubs do not mark as
# ArrayLike-compatible, so Any is the pragmatic signature.
_Vec = Any


def edge(
    open: _Vec,
    high: _Vec,
    low: _Vec,
    close: _Vec,
    sign: bool = False,
) -> float:
    """
    Efficient Estimation of Bid-Ask Spreads from Open, High, Low, and Close Prices

    Implements the efficient estimator of bid-ask spreads from open, high, low,
    and close prices described in Ardia, Guidotti, & Kroencke (JFE, 2024):
    https://doi.org/10.1016/j.jfineco.2024.103916

    Parameters
    ----------
    - `open`: array-like
        Vector of open prices sorted in ascending order of the timestamp.
    - `high`: array-like
        Vector of high prices sorted in ascending order of the timestamp.
    - `low`: array-like
        Vector of low prices sorted in ascending order of the timestamp.
    - `close`: array-like
        Vector of close prices sorted in ascending order of the timestamp.
    - `sign`:
        If True, return ``sign(s2) * sqrt(|s2|)``. If False (default), return
        ``sqrt(|s2|)``, the bidask package's default. ``edge_rolling`` and
        ``edge_expanding`` use the same two conventions.

    Returns
    -------
    float
        The spread estimate. A value of 0.01 corresponds to a spread of 1%.

    Notes
    -----
    For the paper's Eq. (26) convention (negative squared spreads reported
    as zero), wrap the result with ``paper_spread``::

        from estimators import edge, paper_spread
        spread = paper_spread(edge(o, h, l, c, sign=True))
    """
    s2 = edge_moments(open, high, low, close).s2

    # sqrt(|s2|), optionally signed (the bidask package's conventions).
    s = np.sqrt(np.abs(s2))
    if sign:
        s *= np.sign(s2)

    return float(s)


def paper_spread(signed_root: float) -> float:
    """Apply Ardia-Guidotti-Kroencke (2024, Eq. 26) to a signed-root spread.

    The paper reports a negative squared-spread estimate as zero (JFE §3.2):
    ``S_hat = sqrt(max(s2, 0))``. Given the signed root
    ``sign(s2) * sqrt(|s2|)`` (what ``edge(..., sign=True)`` or any of the
    four DGE building blocks from ``edge_moments`` return), this reduces to
    ``max(0, signed_root)`` — the signed root of a negative s2 is itself
    negative, so flooring the signed root at zero is equivalent to flooring
    s2 at zero and then taking the non-negative root.

    This single function is the one place in the repository that implements
    Eq. (26). Monte Carlo (``monte_carlo.py``) and anything downstream that
    wants the paper's number should call it rather than reimplementing the
    ``max(0, ·)``.

    NaN propagates.
    """
    if np.isnan(signed_root):
        return float(signed_root)
    return float(max(0.0, signed_root))
