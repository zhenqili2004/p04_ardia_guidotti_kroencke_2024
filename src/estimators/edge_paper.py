"""
EDGE written directly from the equations of Ardia, Guidotti & Kroencke (2024).

Reference
---------
Ardia, D., Guidotti, E., Kroencke, T.A. (2024). "Efficient estimation of
bid-ask spreads from open, high, low, and close prices." *Journal of
Financial Economics*, 161, 103916.
https://doi.org/10.1016/j.jfineco.2024.103916

Why this module exists
----------------------
``edge()`` / ``edge_moments()`` are the upstream bidask arithmetic moved into
this repository unchanged; the extension relies on them being bit-identical
to the package. Agreement between a copy and its original says nothing about
whether we understood the estimator. This module is a second, independent
implementation: it was written from Section 3, Table 1 and Appendix A of the
paper only, without reading ``edge_moments.py`` or the bidask source, and is
tested against the installed ``bidask`` package (the oracle) in
``src/tests/test_edge_paper.py``. Nothing in the pipeline calls it; it is
there to be checked.

Equation map (notation follows the paper; t = 2, ..., T)
---------------------------------------------------------
Block 1, log prices (Eq. 4, ``p = log P``):
    o_t, h_t, l_t, c_t are log open, high, low, close.

Block 2, mid-range (defined with Eqs. 6 and 8; Table 1, "Prices"):
    eta_t = (h_t + l_t) / 2.

Block 3, no-trade indicator (Eq. 7):
    tau_t = 0 if h_t = l_t = c_{t-1}, and 1 otherwise.

Block 4, probabilities and coefficients (Eq. 15, Appendix A.3, Table 1,
"Coefficients"):
    p_o = P[o_t != h_t, tau_t = 1] + P[o_t != l_t, tau_t = 1]
    p_c = P[c_{t-1} != h_{t-1}, tau_t = 1] + P[c_{t-1} != l_{t-1}, tau_t = 1]
    pi_o = -8 / p_o,    pi_c = -8 / p_c.

Block 5, de-meaned returns (Eq. 9):
    rbar_t = r_t - tau_t * E[r_t] / E[tau_t].
    In Table 1 and Eqs. (19)-(24) only the *first* factor of each product
    carries the bar: the return that lies between the end of period t-1 and
    the end of period t, which Appendix A.1 shows is zero whenever
    tau_t = 0. The second factor is the raw return.

Block 6, the four discrete generalized estimators (Table 1):
    OHL :  S_o^2 = pi_o E[ rbar(eta_t - o_t)     (o_t - eta_{t-1}) ]
    OHLC:  S_o^2 = pi_o E[ rbar(eta_t - o_t)     (o_t - c_{t-1})   ]
    CHL :  S_c^2 = pi_c E[ rbar(eta_t - c_{t-1}) (c_{t-1} - eta_{t-1}) ]
    CHLO:  S_c^2 = pi_c E[ rbar(o_t - c_{t-1})   (c_{t-1} - eta_{t-1}) ]

Block 7, moment conditions (Eqs. 19-20, written out in Eq. 24):
    x_{1,t} = pi_o/2 rbar(eta_t - o_t)(o_t - eta_{t-1})
              + pi_c/2 rbar(eta_t - c_{t-1})(c_{t-1} - eta_{t-1})
    x_{2,t} = pi_o/2 rbar(eta_t - o_t)(o_t - c_{t-1})
              + pi_c/2 rbar(o_t - c_{t-1})(c_{t-1} - eta_{t-1})

Block 8, GMM with a diagonal Omega (Eqs. 21-23, 25):
    w_1 = Var[x_2] / (Var[x_1] + Var[x_2]),
    w_2 = Var[x_1] / (Var[x_1] + Var[x_2]),
    S^2 = w_1 E[x_1] + w_2 E[x_2].

Block 9, reporting (Section 3.2):
    ``edge_paper`` returns sqrt(|S^2|), the "square root of the modulus"
    alternative of Section 3.2 and the bidask default, or the signed root
    sign(S^2) sqrt(|S^2|) when ``sign=True``. The paper's own zero floor,
    Eq. (26), is ``paper_spread(edge_paper(..., sign=True))``; it lives in
    ``edge.py`` and is not repeated here.

Sample counterparts
-------------------
"For estimation, the usual sample counterparts replace the expectations and
variances" (Section 3.1). Every E[.] is a sample mean over t = 2, ..., T of
the observations at which that quantity is defined, and every P[.] is the
sample mean of the corresponding 0/1 indicator. Var[.] is the sample
variance; Eq. (25) uses only the ratio of the two variances, and x_1 and
x_2 are built from the same six prices, so the degrees-of-freedom
correction cancels.

Missing values and undefined cases
----------------------------------
A NaN price makes every per-period quantity that uses it NaN; such periods
drop out of the sample means. The estimate is NaN when:

* there are fewer than 3 bars (Eq. 24 needs period t-1, so fewer than two
  periods of moments remain);
* fewer than two periods have tau_t = 1. Eq. (10) identifies the spread
  from a covariance conditional on tau_t = 1, and a sample covariance needs
  at least two observations; with one, every de-meaned return in Eq. (9)
  is zero;
* p_o or p_c is zero, so pi_o or pi_c in Table 1 is undefined.

If Var[x_1] + Var[x_2] is exactly zero, Eq. (25) is 0/0. The moments then
carry no information to weight them by, and the code falls back to the
identity weighting matrix in Eq. (22) (w_1 = w_2 = 1/2), the "GMM"
variant the paper also reports alongside EDGE. This also covers a sample
in which missing prices leave only one period with defined moments; there
bidask's weights come from floating-point round-off in its variances, so
the two implementations can differ (see ``test_edge_paper.py``, section 3).

These rules were set by calling ``bidask.edge`` on purpose-built inputs and
reading its output, not its code; ``test_edge_paper.py`` pins each one.
"""

from typing import Any, NamedTuple

import numpy as np

# See src/estimators/edge.py for why `_Vec` is Any rather than a precise union.
_Vec = Any


class EdgePaperTerms(NamedTuple):
    """Intermediate quantities of the paper's EDGE estimator.

    ``ohl``, ``ohlc``, ``chl`` and ``chlo`` are the four squared-spread
    estimates of Table 1 (each a sample mean over the periods where it is
    defined). ``w1``, ``w2`` are the Eq. (25) weights and ``s2`` is the
    Eq. (23) estimate of the mean squared spread. All fields are NaN when
    the estimator is undefined (see the module docstring).
    """

    pi_o: float
    pi_c: float
    ohl: float
    ohlc: float
    chl: float
    chlo: float
    w1: float
    w2: float
    s2: float


_UNDEFINED = EdgePaperTerms(*([np.nan] * len(EdgePaperTerms._fields)))


def _differs(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Indicator 1{a != b} as floats; NaN where either side is missing."""
    out = (a != b).astype(float)
    out[np.isnan(a) | np.isnan(b)] = np.nan
    return out


def _mean(x: np.ndarray) -> float:
    """Sample mean over the defined (non-NaN) observations; NaN if none."""
    x = x[~np.isnan(x)]
    return float(x.mean()) if x.size else np.nan


def _var(x: np.ndarray) -> float:
    """Sample variance (divisor n) over the defined observations; NaN if none."""
    x = x[~np.isnan(x)]
    return float(((x - x.mean()) ** 2).mean()) if x.size else np.nan


def edge_paper_terms(open: _Vec, high: _Vec, low: _Vec, close: _Vec) -> EdgePaperTerms:
    """Compute the paper's EDGE building blocks from OHLC prices.

    Parameters
    ----------
    open, high, low, close : array-like
        Prices in ascending time order, all of the same length. NaN marks a
        missing price.

    Returns
    -------
    EdgePaperTerms
        pi_o, pi_c, the four Table 1 estimates, the Eq. (25) weights and
        the Eq. (23) estimate ``s2``. All NaN if the estimator is undefined.
    """
    prices = [np.asarray(x, dtype=float).ravel() for x in (open, high, low, close)]
    if len({p.size for p in prices}) != 1:
        raise ValueError("Open, high, low, and close prices must have the same length")
    if prices[0].size < 3:
        return _UNDEFINED

    # Block 1 (Eq. 4): log prices.
    with np.errstate(divide="ignore", invalid="ignore"):
        o, h, l, c = (np.log(p) for p in prices)  # noqa: E741

    # Align period t with period t-1 for t = 2, ..., T.
    o_t, h_t, l_t = o[1:], h[1:], l[1:]
    h_prev, l_prev, c_prev = h[:-1], l[:-1], c[:-1]

    # Block 2 (Eqs. 6 and 8, Table 1): mid-range of high and low log prices.
    eta_t = (h_t + l_t) / 2
    eta_prev = (h_prev + l_prev) / 2

    # Block 3 (Eq. 7): tau_t = 0 iff h_t = l_t = c_{t-1}.
    all_equal = (1 - _differs(h_t, l_t)) * (1 - _differs(l_t, c_prev))
    tau = 1 - all_equal
    if np.count_nonzero(tau == 1) < 2:
        return _UNDEFINED

    # Block 4 (Eq. 15, Table 1): joint probabilities with tau_t = 1, and pi.
    p_o = _mean(_differs(o_t, h_t) * tau) + _mean(_differs(o_t, l_t) * tau)
    p_c = _mean(_differs(c_prev, h_prev) * tau) + _mean(_differs(c_prev, l_prev) * tau)
    if not (p_o > 0 and p_c > 0):
        return _UNDEFINED
    pi_o = -8 / p_o
    pi_c = -8 / p_c

    # Block 5 (Eq. 9): de-mean a return that is zero whenever tau_t = 0.
    mean_tau = _mean(tau)

    def demeaned(r: np.ndarray) -> np.ndarray:
        return r - tau * _mean(r) / mean_tau

    # Block 6 (Table 1): per-period products whose means, times pi, are the DGEs.
    ohl_t = demeaned(eta_t - o_t) * (o_t - eta_prev)
    ohlc_t = demeaned(eta_t - o_t) * (o_t - c_prev)
    chl_t = demeaned(eta_t - c_prev) * (c_prev - eta_prev)
    chlo_t = demeaned(o_t - c_prev) * (c_prev - eta_prev)

    # Block 7 (Eqs. 19-20, 24): the two moment conditions, period by period.
    x1 = pi_o / 2 * ohl_t + pi_c / 2 * chl_t
    x2 = pi_o / 2 * ohlc_t + pi_c / 2 * chlo_t

    # Block 8 (Eqs. 21-23, 25): inverse-variance weights and S^2.
    var_x1, var_x2 = _var(x1), _var(x2)
    if var_x1 + var_x2 > 0:
        w1 = var_x2 / (var_x1 + var_x2)
        w2 = var_x1 / (var_x1 + var_x2)
    else:
        # Eq. (25) is 0/0; use Eq. (22) with the identity weighting matrix.
        w1 = w2 = 0.5
    s2 = w1 * _mean(x1) + w2 * _mean(x2)

    return EdgePaperTerms(
        pi_o=pi_o,
        pi_c=pi_c,
        ohl=pi_o * _mean(ohl_t),
        ohlc=pi_o * _mean(ohlc_t),
        chl=pi_c * _mean(chl_t),
        chlo=pi_c * _mean(chlo_t),
        w1=w1,
        w2=w2,
        s2=s2,
    )


def edge_paper(
    open: _Vec, high: _Vec, low: _Vec, close: _Vec, sign: bool = False
) -> float:
    """EDGE spread estimate written from the paper's equations.

    Returns the same quantity as ``estimators.edge``: ``sqrt(|S^2|)`` or,
    with ``sign=True``, ``sign(S^2) * sqrt(|S^2|)``, where ``S^2`` is
    Eq. (23). For the paper's zero floor (Eq. 26) use
    ``paper_spread(edge_paper(..., sign=True))``.

    Parameters
    ----------
    open, high, low, close : array-like
        Prices in ascending time order, all of the same length. NaN marks a
        missing price.
    sign : bool, default False
        Return the signed root instead of the root of the modulus.

    Returns
    -------
    float
        Proportional spread (0.01 = 1%), or NaN when the estimator is
        undefined (see the module docstring).
    """
    s2 = edge_paper_terms(open, high, low, close).s2
    if np.isnan(s2):
        return np.nan
    root = float(np.sqrt(abs(s2)))
    return float(np.sign(s2)) * root if sign else root
