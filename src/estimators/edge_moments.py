"""
EDGE's moment conditions, computed from the equations of Ardia, Guidotti &
Kroencke (2024): the one place in this repository where EDGE is computed.

`edge()` (in edge.py) is a thin wrapper around `edge_moments()`.
`edge_rolling()` and `edge_expanding()` take their per-period building blocks
from `_period_terms()` below and apply the same equations window by window.
The extension's diagnostics (src/extension/) and the Table 2 reproduction
read the per-bar moment series from here.

Reference
---------
Ardia, D., Guidotti, E., Kroencke, T.A. (2024). "Efficient estimation of
bid-ask spreads from open, high, low, and close prices." *Journal of
Financial Economics*, 161, 103916.
https://doi.org/10.1016/j.jfineco.2024.103916

Provenance
----------
The first version of this module was the upstream bidask code, ported in
7817065 and credited in 8fbdb9b. It has been replaced by the implementation
below, written from Section 3, Table 1 and Appendix A of the paper without
reference to the bidask source. bidask (https://github.com/eguidotti/bidask,
(c) 2024 Emanuele Guidotti, MIT License; see LICENSE-bidask.txt) is kept as
the test oracle: the tests compare against the installed package within
1e-10 (`extension.criteria.EDGE_VS_BIDASK_ABS_TOL`), and against the
intermediate values the author publishes for the reference data.

What it returns
---------------
EDGE (eqs. 19-25) averages two moment conditions, each the mean of two
"discrete generalized estimators" (DGEs, the paper's Table 1):

    x1_t = (OHL_t  + CHL_t ) / 2
    x2_t = (OHLC_t + CHLO_t) / 2

Under the paper's Assumptions 1-3 (fundamental returns serially
uncorrelated and uncorrelated with bid-ask bounces; bounces serially
uncorrelated with mean zero), x1 and x2 each have expectation
S^2 = (S_o^2 + S_c^2) / 2, the mean squared effective spread of the open and
close trades (eqs. 19-20). Of the four DGEs, OHL and OHLC estimate the open
spread S_o^2, and CHL and CHLO the close spread S_c^2 (Table 1); the two
coincide when the open and close trades pay the same spread. The
coefficients pi_o = -8 / po and pi_c = -8 / pc account for discretely
observed prices: they correct for the open (previous close) trade being
itself the high or low trade of its bar (Appendix A.2). Returns are
de-meaned with the indicator tau_t (eqs. 7, 9), which is 0 when
h_t = l_t = c_{t-1}: bar t had no trade, or every trade was at the previous
close. EDGE weights the two means to minimise variance:

    w1 = Var[x2] / (Var[x1] + Var[x2]),   w2 = Var[x1] / (Var[x1] + Var[x2])
    S_hat^2 = w1 * mean(x1) + w2 * mean(x2)

Equation map
------------
Entry t of every series uses bars t-1 and t (the paper's period t).

Block 1, log prices (Eq. 4, p = log P): o, h, l, c.

Block 2, mid-range (defined with Eqs. 6 and 8; Table 1, "Prices"):
    eta_t = (h_t + l_t) / 2.

Block 3, no-trade indicator (Eq. 7):
    tau_t = 0 if h_t = l_t = c_{t-1}, and 1 otherwise.

Block 4, probabilities and coefficients (Eq. 15, Appendix A.3, Table 1):
    po = P[o_t != h_t, tau_t = 1] + P[o_t != l_t, tau_t = 1]
    pc = P[c_{t-1} != h_{t-1}, tau_t = 1] + P[c_{t-1} != l_{t-1}, tau_t = 1]
    pt = P[tau_t = 1],   pi_o = -8 / po,   pi_c = -8 / pc.

Block 5, de-meaned returns (Eq. 9): rbar_t = r_t - tau_t * E[r_t] / E[tau_t].
    In Table 1 and Eqs. (19)-(24) only the first factor of each product
    carries the bar: the return between the end of period t-1 and the end
    of period t, which is zero whenever tau_t = 0 (Appendix A.1). The
    second factor is the raw return. With

        r1 = eta_t - o_t,        r2 = o_t - eta_{t-1},
        r3 = eta_t - c_{t-1},    r4 = c_{t-1} - eta_{t-1},
        r5 = o_t - c_{t-1},

    the first factors are r1 (OHL, OHLC), r3 (CHL) and r5 (CHLO).

Block 6, the four DGEs per period (Table 1):
    OHL_t  = pi_o rbar1_t r2_t      OHLC_t = pi_o rbar1_t r5_t
    CHL_t  = pi_c rbar3_t r4_t      CHLO_t = pi_c rbar5_t r4_t

Block 7, moment conditions (Eqs. 19-20, written out in Eq. 24): x1, x2 above.

Block 8, GMM with a diagonal Omega (Eqs. 21-23, 25): w1, w2, S_hat^2 above.

Sample counterparts, missing values, undefined cases
----------------------------------------------------
"For estimation, the usual sample counterparts replace the expectations and
variances" (Section 3.1). Every E[.] and P[.] is a sample mean over the
periods at which that quantity is defined, and Var[.] is the sample
variance (divisor n; Eq. 25 uses only the ratio of the two, and x1 and x2
are defined on the same periods, so the divisor cancels). A missing price
makes every per-period quantity that uses it NaN.

EDGE is undefined, and every series and `s2`, `w1`, `w2` are NaN, when:

* there are fewer than 3 bars;
* fewer than two periods have tau_t = 1. Eq. (10) identifies the spread from
  a covariance conditional on tau_t = 1, and a sample covariance needs two
  observations; with one, every de-meaned return in Eq. (9) is zero;
* po or pc is zero, so pi_o or pi_c (Table 1) is undefined.

When the variances of x1 and x2 do not add up to a positive number, Eq. (25)
is 0/0 and EDGE uses the identity weighting matrix of Eq. (22):
w1 = w2 = 0.5. This also covers variances that are NaN (for example when
every open is missing, so po and x1, x2 are NaN), where `s2` is NaN.

These rules were set by calling the bidask package on purpose-built inputs
and reading its output, not its code. One case differs: when missing prices
leave exactly one period with moments, both variances are zero in exact
arithmetic; this module then gives equal weights, while bidask's output
moves with floating-point round-off (a one-ulp change in a price brings it
to the equal-weight value). See src/tests/test_edge_vs_bidask.py, section 3.
"""

from dataclasses import dataclass
from typing import Any, NamedTuple

import numpy as np

# See src/estimators/edge.py for why `_Vec` is Any rather than a precise union.
_Vec = Any


@dataclass(frozen=True)
class EdgeMoments:
    """
    EDGE's per-bar moment conditions and the quantities built from them.

    Every array has one entry per input bar. Entry t uses bars t-1 and t, so
    entry 0 is always NaN; entries are also NaN where an input is missing.
    When EDGE is undefined (fewer than 3 bars, fewer than 2 bars with
    tau_t = 1, or `po` or `pc` equal to zero), every array is all-NaN and
    `s2`, `w1`, `w2` are NaN. When the variances of x1 and x2 do not add up
    to a positive number, including when they are NaN (for example when
    every open is missing), EDGE uses equal weights (Eq. 22 with the
    identity matrix): `w1 = w2 = 0.5` and `s2 = (mean(x1) + mean(x2)) / 2`,
    which is NaN if either mean is.

    Attributes
    ----------
    x1, x2 : np.ndarray
        The two moment conditions, x1 = (OHL + CHL) / 2 and
        x2 = (OHLC + CHLO) / 2, in squared log-spread units (Eq. 24).
    ohl, chl, ohlc, chlo : np.ndarray
        The four DGE building blocks (paper's Table 1). OHL and OHLC
        estimate the open spread S_o^2, CHL and CHLO the close spread S_c^2.
    po, pc, pt : float
        Probabilities estimated from the data:
        po = P[o_t != h_t, tau_t = 1] + P[o_t != l_t, tau_t = 1],
        pc = P[c_{t-1} != h_{t-1}, tau_t = 1] + P[c_{t-1} != l_{t-1}, tau_t = 1],
        pt = P[tau_t = 1]. The DGEs are scaled by pi_o = -8 / po and
        pi_c = -8 / pc (paper's Table 1).
    w1, w2 : float
        EDGE's weights on mean(x1) and mean(x2) (Eq. 25); w1 + w2 = 1.
    s2 : float
        Signed squared spread, w1 * mean(x1) + w2 * mean(x2) (Eq. 23).
        `edge()` returns sqrt(|s2|), with the sign of s2 when `sign=True`.
    """

    x1: np.ndarray
    x2: np.ndarray
    ohl: np.ndarray
    chl: np.ndarray
    ohlc: np.ndarray
    chlo: np.ndarray
    po: float
    pc: float
    pt: float
    w1: float
    w2: float
    s2: float


class _PeriodTerms(NamedTuple):
    """Per-period building blocks (Blocks 1-5), one entry per bar, entry 0 NaN.

    The indicators are NaN where a price they compare is missing. ``complete``
    marks the periods where all six prices that x1 and x2 use are present
    (o_t, h_t, l_t, h_{t-1}, l_{t-1}, c_{t-1}).
    """

    tau: np.ndarray
    open_high: np.ndarray  # 1{o_t != h_t} tau_t
    open_low: np.ndarray  # 1{o_t != l_t} tau_t
    close_high: np.ndarray  # 1{c_{t-1} != h_{t-1}} tau_t
    close_low: np.ndarray  # 1{c_{t-1} != l_{t-1}} tau_t
    r1: np.ndarray  # eta_t - o_t
    r2: np.ndarray  # o_t - eta_{t-1}
    r3: np.ndarray  # eta_t - c_{t-1}
    r4: np.ndarray  # c_{t-1} - eta_{t-1}
    r5: np.ndarray  # o_t - c_{t-1}
    complete: np.ndarray


def _differs(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Indicator 1{a != b} as floats; NaN where either side is missing."""
    out = (a != b).astype(float)
    out[np.isnan(a) | np.isnan(b)] = np.nan
    return out


def _period_terms(open: _Vec, high: _Vec, low: _Vec, close: _Vec) -> _PeriodTerms:
    """Blocks 1-5: log prices, mid-ranges, tau, indicators and returns."""
    prices = [np.asarray(x, dtype=float).ravel() for x in (open, high, low, close)]
    if len({p.size for p in prices}) != 1:
        raise ValueError("Open, high, low, and close prices must have the same length")

    # Block 1 (Eq. 4): log prices.
    with np.errstate(divide="ignore", invalid="ignore"):
        o, h, l, c = (np.log(p) for p in prices)  # noqa: E741

    # Period t pairs bar t with bar t-1; entry 0 has no previous bar.
    def lag(x: np.ndarray) -> np.ndarray:
        return np.concatenate(([np.nan], x[:-1]))

    h_prev, l_prev, c_prev = lag(h), lag(l), lag(c)

    # Block 2: mid-range of the high and low log prices.
    eta = (h + l) / 2
    eta_prev = (h_prev + l_prev) / 2

    # Block 3 (Eq. 7): tau_t = 0 iff h_t = l_t = c_{t-1}.
    tau = 1 - (1 - _differs(h, l)) * (1 - _differs(l, c_prev))

    terms = _PeriodTerms(
        tau=tau,
        # Block 4 (Table 1): joint events {price differs, tau_t = 1}.
        open_high=_differs(o, h) * tau,
        open_low=_differs(o, l) * tau,
        close_high=_differs(c_prev, h_prev) * tau,
        close_low=_differs(c_prev, l_prev) * tau,
        # Block 5: the returns entering Table 1 (de-meaned where they are used).
        r1=eta - o,
        r2=o - eta_prev,
        r3=eta - c_prev,
        r4=c_prev - eta_prev,
        r5=o - c_prev,
        complete=~np.isnan(o + h + l + h_prev + l_prev + c_prev),
    )
    # Entry 0 is not a period, even where a term (eta_0 - o_0) is computable.
    # `terms` is a NamedTuple of NumPy arrays, so `x[:1] = np.nan` writes into
    # those arrays in place; the tuple itself is unchanged. The last field,
    # `complete`, is boolean and cannot hold NaN; it is already False at
    # entry 0, because the lagged prices are NaN there.
    for x in terms[:-1]:
        x[:1] = np.nan
    return terms


def _mean(x: np.ndarray) -> float:
    """Sample mean over the defined (non-NaN) observations; NaN if none."""
    x = x[~np.isnan(x)]
    return float(x.mean()) if x.size else np.nan


def _var(x: np.ndarray) -> float:
    """Sample variance (divisor n) over the defined observations; NaN if none."""
    x = x[~np.isnan(x)]
    return float(((x - x.mean()) ** 2).mean()) if x.size else np.nan


def _is_defined(n_tau: Any, po: Any, pc: Any) -> Any:
    """Whether EDGE is defined: two periods with tau_t = 1, and po, pc != 0.

    Works element-wise on arrays (one entry per window). A NaN po or pc
    (nothing to measure it on) is not "zero": the estimate goes on and comes
    out NaN, with equal weights.
    """
    return (np.asarray(n_tau) >= 2) & (np.asarray(po) != 0) & (np.asarray(pc) != 0)


def _weights(var_x1: Any, var_x2: Any) -> tuple[Any, Any]:
    """Eq. (25), or Eq. (22) with the identity matrix when Eq. (25) is 0/0.

    Works element-wise on arrays (one entry per window).
    """
    total = np.asarray(var_x1 + var_x2, dtype=float)
    positive = total > 0  # False for NaN too
    safe = np.where(positive, total, 1.0)
    w1 = np.where(positive, var_x2 / safe, 0.5)
    w2 = np.where(positive, var_x1 / safe, 0.5)
    return w1, w2


def _undefined_moments(
    nobs: int, po: float = np.nan, pc: float = np.nan, pt: float = np.nan
) -> EdgeMoments:
    """Return the all-NaN result used when EDGE is undefined."""
    nan = np.full(nobs, np.nan)
    return EdgeMoments(
        x1=nan,
        x2=nan.copy(),
        ohl=nan.copy(),
        chl=nan.copy(),
        ohlc=nan.copy(),
        chlo=nan.copy(),
        # float() so the fields stay Python floats whatever the caller passes
        # (today `_mean()` already returns one).
        po=float(po),
        pc=float(pc),
        pt=float(pt),
        w1=np.nan,
        w2=np.nan,
        s2=np.nan,
    )


def edge_moments(open: _Vec, high: _Vec, low: _Vec, close: _Vec) -> EdgeMoments:
    """
    Compute EDGE's moment conditions from open, high, low and close prices.

    Parameters
    ----------
    open, high, low, close : array-like
        Prices sorted in ascending order of the timestamp, all the same
        length. Missing values (NaN) are allowed.

    Returns
    -------
    EdgeMoments
        Per-bar moment series aligned with the input, plus EDGE's weights
        and signed squared spread. See `EdgeMoments` for the fields.

    Raises
    ------
    ValueError
        If the four inputs do not have the same length.

    Examples
    --------
    Four bars whose log prices (in percent) are chosen so that the moments
    can be worked out by hand (src/tests/test_edge_moments.py does it step
    by step). Every open and close lies strictly inside its bar's range, so
    po = pc = 2 and pt = 1.

    >>> import numpy as np
    >>> logp = np.array([[0, 4, -2, 2], [3, 5, -1, 1], [0, 3, -3, -1], [-2, 2, -4, 1]])
    >>> o, h, l, c = np.exp(logp.T / 100)
    >>> m = edge_moments(o, h, l, c)
    >>> [round(float(v), 4) for v in m.x1[1:] * 1e4]  # x1 in percent^2
    [3.3333, -1.3333, 4.6667]
    >>> [round(float(v), 4) for v in m.x2[1:] * 1e4]
    [-0.6667, -1.3333, 0.6667]
    >>> round(m.w1, 6) == round(7 / 74, 6)
    True
    """
    p = _period_terms(open, high, low, close)
    nobs = p.tau.size
    if nobs < 3:
        return _undefined_moments(nobs)

    # Block 4: probabilities, each a mean over the periods where it is defined.
    pt = _mean(p.tau)
    po = _mean(p.open_high) + _mean(p.open_low)
    pc = _mean(p.close_high) + _mean(p.close_low)
    if not _is_defined(np.count_nonzero(p.tau == 1), po, pc):
        return _undefined_moments(nobs, po, pc, pt)
    pi_o = -8 / po
    pi_c = -8 / pc

    # Block 5 (Eq. 9): de-mean the first factor of each product.
    def demeaned(r: np.ndarray) -> np.ndarray:
        return r - p.tau * _mean(r) / pt

    rbar1, rbar3, rbar5 = demeaned(p.r1), demeaned(p.r3), demeaned(p.r5)

    # Block 6 (Table 1): the four DGEs, period by period.
    ohl = pi_o * rbar1 * p.r2
    ohlc = pi_o * rbar1 * p.r5
    chl = pi_c * rbar3 * p.r4
    chlo = pi_c * rbar5 * p.r4

    # Block 7 (Eqs. 19-20, 24): the two moment conditions.
    x1 = (ohl + chl) / 2
    x2 = (ohlc + chlo) / 2

    # Block 8 (Eqs. 21-23, 25): weights and the squared spread.
    w1, w2 = _weights(_var(x1), _var(x2))
    s2 = w1 * _mean(x1) + w2 * _mean(x2)

    return EdgeMoments(
        x1=x1,
        x2=x2,
        ohl=ohl,
        chl=chl,
        ohlc=ohlc,
        chlo=chlo,
        po=po,
        pc=pc,
        pt=pt,
        w1=float(w1),
        w2=float(w2),
        s2=float(s2),
    )
