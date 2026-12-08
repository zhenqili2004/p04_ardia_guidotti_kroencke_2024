"""
GMM estimator with identity weighting matrix.

Ardia, Guidotti & Kroencke (2024, JFE Eq. 22) write the two moment conditions
mean(x1) and mean(x2) as a GMM problem; the Efficient Discrete Generalized
Estimator (EDGE) is the solution with the optimal diagonal weighting matrix
W = Omega^{-1}, which minimises variance. For comparison, the paper also
reports the GMM solution with the **identity** weighting matrix W = I (Figure
3's ``GMM`` line). Plugging W = I into Eq. 22 reduces to the equal-weight
average:

    S^2_GMM = (mean(x1) + mean(x2)) / 2 .

Independent of ``edge_moments``'s equal-weight fallback (which only triggers
when the variances of x1 and x2 do not add up to a positive number): here we
*always* apply equal weights, so the output is a comparison line, not EDGE.

Reference
---------
Ardia, D., Guidotti, E., Kroencke, T.A. (2024). *Efficient estimation of
bid-ask spreads from open, high, low, and close prices.* Journal of Financial
Economics, 161, 103916. https://doi.org/10.1016/j.jfineco.2024.103916
"""

import warnings
from typing import Any

import numpy as np

from .edge_moments import edge_moments

# See src/estimators/edge.py for why `_Vec` is Any rather than a precise union.
_Vec = Any


def gmm_identity(
    open: _Vec,
    high: _Vec,
    low: _Vec,
    close: _Vec,
    sign: bool = False,
) -> float:
    """
    GMM spread estimator with identity weighting matrix (paper's Figure 3 ``GMM``).

    Equal-weight average of EDGE's two moment conditions:
    ``S^2 = (mean(x1) + mean(x2)) / 2``, then the ``sqrt(|s2|)`` (or signed
    root) convention matching ``edge()``.

    Parameters
    ----------
    open, high, low, close : array-like
        Prices sorted in ascending timestamp order, same length. Missing
        values (NaN) are allowed. ``edge_moments`` handles alignment and
        per-bar NaN propagation; this function only combines the two means.
    sign : bool, default False
        If True, return ``sign(s2) * sqrt(|s2|)``. If False, return
        ``sqrt(|s2|)``. Matches ``edge()``'s convention.

    Returns
    -------
    float
        Spread estimate. A value of 0.01 corresponds to a spread of 1%.
        NaN if either ``mean(x1)`` or ``mean(x2)`` is undefined (fewer than
        3 bars, fewer than 2 informative bars, or every ``x1`` / ``x2``
        entry non-finite).
    """
    moments = edge_moments(open, high, low, close)
    # When edge_moments is undefined every x1 / x2 entry is NaN; nanmean on
    # an all-NaN slice returns NaN with a RuntimeWarning. The NaN is the
    # correct value here, so suppress only that specific warning.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mx1 = float(np.nanmean(moments.x1))
        mx2 = float(np.nanmean(moments.x2))
    if not (np.isfinite(mx1) and np.isfinite(mx2)):
        return float("nan")
    s2 = (mx1 + mx2) / 2.0
    s = float(np.sqrt(abs(s2)))
    if sign:
        s *= float(np.sign(s2))
    return s
