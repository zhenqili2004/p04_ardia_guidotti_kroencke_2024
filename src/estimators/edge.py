"""
EDGE: Efficient Discrete Generalized Estimator of bid-ask spreads.

Numeric results are bit-identical to upstream. The input parameters are
annotated with `_Vec` (`Any`, see below) instead of upstream's `np.array`,
which is a function, not a type, and triggers Pyright errors.

The moment conditions themselves are computed in `edge_moments.py` (moved
there unchanged), so that EDGE is computed in one place and the extension's
diagnostics can reuse the per-bar moments. `edge()` only takes the signed
root of the squared spread that `edge_moments()` returns.

Adapted from bidask (https://github.com/eguidotti/bidask), (c) 2024
Emanuele Guidotti, MIT License; see LICENSE-bidask.txt in this folder.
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
        If True, return ``sign(s2) * sqrt(|s2|)``, the signed root used for
        comparing intermediate values against the bidask oracle. The default
        ``sign=False`` returns ``sqrt(max(s2, 0))``, Ardia-Guidotti-Kroencke
        (2024, Eq. 26) applied to the final estimate — a negative squared
        spread is reported as zero, not as the positive root of its
        absolute value.

    Returns
    -------
    float
        The spread estimate. A value of 0.01 corresponds to a spread of 1%.
    """
    s2 = edge_moments(open, high, low, close).s2

    if sign:
        # Signed root: keeps the sign of s2 so the oracle comparison against
        # bidask (which uses sqrt(|s2|) throughout) can match bit-for-bit.
        return float(np.sign(s2) * np.sqrt(np.abs(s2)))
    # Paper convention (Eq. 26): treat a negative s2 as zero.
    return float(np.sqrt(max(s2, 0.0))) if np.isfinite(s2) else float(s2)
