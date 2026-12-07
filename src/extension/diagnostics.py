"""
Diagnostics built on EDGE's two moment conditions.

Functions
---------
- `rho_hat`: an OHLC-only estimate of order-flow (trade-sign)
  autocorrelation at bar boundaries, rho_hat = 1 - mean(x2) / mean(x1).
- `spread_x1`: a spread estimate that order splitting does not bias when
  bars hold many trades, sqrt(max(mean(x1), 0)).
- `overid_z`: EDGE's over-identification test of E[x1] = E[x2],
  z = mean(x1 - x2) / SE.
- `newey_west_se`: the standard error of a sample mean, Newey-West with
  Bartlett weights.
- `edge_diagnostics`: all of the above, plus EDGE itself and a `reliable`
  flag, from one call.

Why it works
------------
Each trade's log price is the fundamental price plus a bid-ask bounce
Z = (S/2) D, with D = +1 for a buy and -1 for a sell.

x2 = (OHLC + CHLO) / 2 contains the jump o_t - c_{t-1} between the previous
close and the next open. By construction of the bars these are adjacent
trades, so E[x2] involves E[Z_open,t * Z_close,t-1], which the paper's
Assumption 3 (uncorrelated bounces) sets to zero.

x1 = (OHL + CHL) / 2 pairs the open, and the previous close, with the bar
midranges eta = (h + l) / 2 instead. eta does carry bounce, from the high and
low trades. The paper only needs that bounce to be uncorrelated with the
open and close bounces; the one exception, the open (close) trade being
itself the high or low trade (Z_h = Z_o), is what the pi coefficients
correct (Appendix A.2).

Under order splitting the boundary bounces are correlated:
rho_b = E[D_open,t * D_close,t-1]. When bars hold many trades, the high and
low trades are far from the boundary trades and their sign correlation with
them has decayed, so approximately

    E[x1] ~ S^2,    E[x2] ~ (1 - rho_b) S^2.

Hence rho_hat estimates rho_b, and x1 alone still estimates S^2. rho_b
equals the trade-to-trade sign autocorrelation if persistence passes from
trade to trade; if it decays with clock time, rho_b is about rho ** Delta,
where Delta is the time between the two boundary trades.

With few trades per bar the high and low trades sit close to the boundary
trades and share their sign persistence, so E[x1] ~ S^2 fails and rho_hat
is biased. The pi coefficients do not correct this.

Standard errors
---------------
Moment t uses bars t-1 and t, so neighbouring moments share a bar and are
correlated; standard errors therefore use Newey-West with one lag by
default. The standard error of rho_hat comes from the delta method:

    SE(rho_hat) = SE_NW(mean of d_t - rho_hat * x1_t) / mean(x1),
    with d_t = x1_t - x2_t.

The over-identification test
----------------------------
z tests E[x1] = E[x2]. It is a test of rho_b = 0 only when order splitting
is the only departure from the paper's assumptions. Other departures can
trigger it as well (a tick grid can, even with independent signs). In the
simulator's designs with price impact alone (rho = 0) or an opening auction
alone, z stays near zero. A rejection says that the two moment conditions
disagree, not which assumption failed.

When to use it, and when not
----------------------------
- Intended for intraday bars during continuous trading, with many trades
  per bar. See the README's Extension section for the simulation evidence.
- Not for U.S. daily bars: their open and close are set in auctions. In the
  simulator an auction prints at the efficient price itself, with no
  bid-ask bounce; this is a modelling assumption, not a property of real
  auction prices. It removes the terms that identify rho, so rho_hat no
  longer measures rho. In those simulations, with an opening auction only,
  rho_hat is near zero whatever rho is; with both an opening and a closing
  auction, both moments lose their spread term: EDGE is near zero, and
  rho_hat is undefined or a meaningless number (near 1), whatever rho is.
  EDGE's squared-spread target is the mean squared spread of the open and
  close prints, (S_o^2 + S_c^2) / 2, so EDGE estimates
  sqrt((S_o^2 + S_c^2) / 2); with an opening auction only (S_o = 0) that
  is about S / sqrt(2) for a continuous-trading spread S.
- It cannot detect informed trading. In the simulator's price-impact-only
  design (permanent impact alpha with rho = 0, no auctions, no tick grid),
  impact shrinks both moments by the same factor (1 - alpha), so rho_hat
  stays near zero while EDGE measures sqrt(effective spread x realized
  spread). That is a result for this design, not for informed trading in
  general: with order splitting and price impact together, rho_hat is
  biased (upward in our simulations) and z rejects.
"""

import warnings
from dataclasses import dataclass
from statistics import NormalDist
from typing import Any

import numpy as np

from estimators import edge_moments

# See src/estimators/edge.py for why `_Vec` is Any rather than a precise union.
_Vec = Any

# Rule behind `EdgeDiagnostics.reliable` (see `edge_diagnostics`). The bar
# count matches the applicable region in src/extension/criteria.py; an SE of
# 0.10 keeps the 95% interval no wider than about +/- 0.2.
RELIABLE_MIN_BARS = 2000
RELIABLE_MAX_RHO_SE = 0.10
# The bar count is checked on usable data: the number of paired moments
# (x1_t, x2_t) that are defined. Moment t uses bars t-1 and t, so a complete
# sample of RELIABLE_MIN_BARS bars has exactly RELIABLE_MIN_BARS - 1 of them,
# and rows with missing prices add none.
RELIABLE_MIN_MOMENTS = RELIABLE_MIN_BARS - 1


@dataclass(frozen=True)
class EdgeDiagnostics:
    """
    Summary returned by `edge_diagnostics`.

    Attributes
    ----------
    spread : float
        EDGE as the paper reports it, sqrt(max(S_hat^2, 0)): a negative
        squared-spread estimate is reset to zero (Eq. 26). `estimators.edge()`
        follows bidask instead and returns sqrt(|S_hat^2|) by default; `s2`
        allows either convention.
    s2 : float
        EDGE's signed squared spread, w1 * mean(x1) + w2 * mean(x2). A value
        <= 0 is a non-positive estimate.
    spread_x1 : float
        sqrt(max(mean(x1), 0)): the spread from x1 alone, which order
        splitting does not bias when bars hold many trades.
    rho_hat : float
        1 - mean(x2) / mean(x1). NaN if mean(x1) is not positive.
    rho_hat_se : float
        Delta-method Newey-West standard error of `rho_hat`.
    rho_hat_ci : tuple of float
        Normal-approximation interval for rho_b at the requested level.
    z_overid : float
        mean(x1 - x2) / SE_NW(x1 - x2); tests E[x1] = E[x2]. Not specific
        to order splitting (see the module docstring).
    w2 : float
        EDGE's weight on mean(x2). Under order splitting EDGE's squared
        spread is about (1 - w2 * rho_b) * S^2.
    n_bars : int
        Number of input rows, including rows with missing prices.
    n_moments : int
        Number of usable paired moments: bars t >= 1 where both x1_t and
        x2_t are defined. Moment t uses bars t-1 and t, so a complete sample
        of N bars has N - 1, and a missing bar removes the moments on both
        sides of it.
    reliable : bool
        True if n_moments >= RELIABLE_MIN_MOMENTS (that is, at least
        RELIABLE_MIN_BARS complete bars) and rho_hat_se <= RELIABLE_MAX_RHO_SE.
        Rows with missing prices do not count. This checks statistical
        precision only; it cannot detect auctions, a tick grid, or informed
        trading.
    """

    spread: float
    s2: float
    spread_x1: float
    rho_hat: float
    rho_hat_se: float
    rho_hat_ci: tuple[float, float]
    z_overid: float
    w2: float
    n_bars: int
    n_moments: int
    reliable: bool


def newey_west_se(u: _Vec, lags: int = 1) -> float:
    """
    Standard error of the sample mean of `u`, Newey-West with Bartlett weights.

        var = gamma_0 + 2 * sum_{j=1..lags} (1 - j / (lags + 1)) * gamma_j
        SE  = sqrt(max(var, 0) / N)

    where gamma_j = (1/N) sum_t (u_t - u_bar)(u_{t-j} - u_bar) and N is the
    number of finite entries. Non-finite entries are left out of the mean
    and contribute a zero deviation, so they also break the pairs that span
    them. With `lags=1`, var = gamma_0 + gamma_1.

    Parameters
    ----------
    u : array-like
        Series whose mean's standard error is wanted, in time order.
    lags : int, default 1
        Number of autocovariance lags; 0 gives the i.i.d. standard error.

    Returns
    -------
    float
        The standard error, or NaN if fewer than two finite entries.

    Examples
    --------
    >>> round(newey_west_se([0.6, 0.5, 0.1, -0.2, 0.3, 0.2]), 6)
    0.118732
    >>> round(newey_west_se([0.6, 0.5, 0.1, -0.2, 0.3, 0.2], lags=0), 6)
    0.107367
    """
    if lags < 0:
        raise ValueError(f"lags must be >= 0, got {lags}")
    u = np.asarray(u, dtype=float)
    valid = np.isfinite(u)
    n = int(valid.sum())
    if n < 2:
        return np.nan
    dev = np.where(valid, u - u[valid].mean(), 0.0)
    var = float(dev @ dev) / n
    for j in range(1, lags + 1):
        gamma_j = float(dev[j:] @ dev[:-j]) / n
        var += 2.0 * (1.0 - j / (lags + 1)) * gamma_j
    return float(np.sqrt(max(var, 0.0) / n))


# ---------------------------------------------------------------------------
# Moment-level helpers. They take the per-bar series x1 and x2 (as returned
# by estimators.edge_moments) and use only bars where both are finite.
# ---------------------------------------------------------------------------


def _joint(x1: _Vec, x2: _Vec) -> tuple[np.ndarray, np.ndarray]:
    """Return x1, x2 as float arrays, set to NaN wherever either is missing."""
    x1 = np.asarray(x1, dtype=float)
    x2 = np.asarray(x2, dtype=float)
    valid = np.isfinite(x1) & np.isfinite(x2)
    return np.where(valid, x1, np.nan), np.where(valid, x2, np.nan)


def _nanmean(x: np.ndarray) -> float:
    """Mean of the finite entries; NaN (no warning) if there are none."""
    finite = x[np.isfinite(x)]
    return float(finite.mean()) if finite.size else np.nan


def _rho_hat_from_moments(x1: _Vec, x2: _Vec) -> float:
    """rho_hat = 1 - mean(x2) / mean(x1); NaN with a warning if mean(x1) <= 0."""
    x1, x2 = _joint(x1, x2)
    mean_x1 = _nanmean(x1)
    if not np.isfinite(mean_x1) or mean_x1 <= 0:
        warnings.warn(
            f"mean(x1) = {mean_x1:.3g} is not positive, so "
            "rho_hat = 1 - mean(x2) / mean(x1) is undefined; returning NaN. "
            "This happens when the spread is small relative to volatility "
            "or the sample is short.",
            RuntimeWarning,
            stacklevel=3,
        )
        return np.nan
    return 1.0 - _nanmean(x2) / mean_x1


def _rho_hat_se_from_moments(x1: _Vec, x2: _Vec, rho: float, lags: int) -> float:
    """Delta-method SE of rho_hat: SE_NW(mean of d - rho * x1) / mean(x1)."""
    if not np.isfinite(rho):
        return np.nan
    x1, x2 = _joint(x1, x2)
    influence = (x1 - x2) - rho * x1
    return newey_west_se(influence, lags=lags) / _nanmean(x1)


def _overid_z_from_moments(x1: _Vec, x2: _Vec, lags: int) -> float:
    """z = mean(x1 - x2) / SE_NW(x1 - x2)."""
    x1, x2 = _joint(x1, x2)
    d = x1 - x2
    se = newey_west_se(d, lags=lags)
    if not np.isfinite(se) or se == 0:
        return np.nan
    return _nanmean(d) / se


def _spread_from_x1(x1: _Vec) -> float:
    """sqrt(max(mean(x1), 0)); NaN if x1 has no finite entry."""
    mean_x1 = _nanmean(np.asarray(x1, dtype=float))
    if not np.isfinite(mean_x1):
        return np.nan
    return float(np.sqrt(max(mean_x1, 0.0)))


# ---------------------------------------------------------------------------
# Public OHLC-level API: same inputs as estimators.edge().
# ---------------------------------------------------------------------------


def rho_hat(open: _Vec, high: _Vec, low: _Vec, close: _Vec) -> float:
    """
    Estimate order-flow autocorrelation from OHLC prices alone.

    rho_hat = 1 - mean(x2) / mean(x1), where x1 and x2 are EDGE's moment
    conditions. It estimates rho_b, the sign correlation of the two
    adjacent trades at a bar boundary (the previous close and the next
    open); see the module docstring for when that equals the trade-to-trade
    autocorrelation. It is not clipped to [-1, 1]. For its standard error
    use `edge_diagnostics`.

    Parameters
    ----------
    open, high, low, close : array-like
        Prices in ascending timestamp order, as for `estimators.edge()`.

    Returns
    -------
    float
        The estimate, or NaN (with a RuntimeWarning) if mean(x1) is not
        positive.
    """
    m = edge_moments(open, high, low, close)
    return _rho_hat_from_moments(m.x1, m.x2)


def spread_x1(open: _Vec, high: _Vec, low: _Vec, close: _Vec) -> float:
    """
    Spread estimate from EDGE's first moment condition alone.

    sqrt(max(mean(x1), 0)). x1 pairs the open and the previous close with
    the bar midranges (h + l) / 2 rather than with each other, so, unlike
    EDGE, it is not biased downward by order splitting (autocorrelated trade
    signs) as long as bars hold many trades; with few trades per bar the
    high and low trades share the boundary trades' sign persistence and x1
    is biased too. It is noisier than EDGE when the paper's assumptions
    hold. A value of 0.01 is a spread of 1%.

    Parameters
    ----------
    open, high, low, close : array-like
        Prices in ascending timestamp order, as for `estimators.edge()`.

    Returns
    -------
    float
        The estimate (0 if mean(x1) <= 0), or NaN if EDGE is undefined.
    """
    return _spread_from_x1(edge_moments(open, high, low, close).x1)


def overid_z(open: _Vec, high: _Vec, low: _Vec, close: _Vec, lags: int = 1) -> float:
    """
    Over-identification test of EDGE's two moment conditions.

    z = mean(x1 - x2) / SE_NW(x1 - x2) tests E[x1] = E[x2]. Under the
    paper's assumptions both moments estimate S^2, so z is approximately
    standard normal. Order splitting (rho_b > 0) makes mean(x2) smaller and
    z positive, but a rejection is not evidence of order splitting in
    particular: a tick grid can also trigger it. In the simulator's designs
    with price impact alone (rho = 0) or an opening auction alone, z stays
    near zero; with order splitting and price impact together it rejects.

    Parameters
    ----------
    open, high, low, close : array-like
        Prices in ascending timestamp order, as for `estimators.edge()`.
    lags : int, default 1
        Newey-West lags.

    Returns
    -------
    float
        The z statistic, or NaN if it cannot be computed.
    """
    m = edge_moments(open, high, low, close)
    return _overid_z_from_moments(m.x1, m.x2, lags=lags)


def edge_diagnostics(
    open: _Vec,
    high: _Vec,
    low: _Vec,
    close: _Vec,
    lags: int = 1,
    level: float = 0.95,
) -> EdgeDiagnostics:
    """
    EDGE together with its order-flow diagnostics, from one call.

    Computes EDGE's moments once and returns EDGE, the rho-robust spread
    `spread_x1`, `rho_hat` with its standard error and interval, the
    over-identification z, EDGE's weight `w2`, and a `reliable` flag.

    The `reliable` flag is True when there are at least RELIABLE_MIN_MOMENTS
    usable paired moments (RELIABLE_MIN_BARS complete bars; rows with
    missing prices do not count) and SE(rho_hat) <= RELIABLE_MAX_RHO_SE. It
    uses observable quantities only and checks statistical precision only:
    it cannot tell
    whether the bars contain auctions, a binding tick grid, or informed
    trading, which bias the estimates (see the module docstring).

    Parameters
    ----------
    open, high, low, close : array-like
        Prices in ascending timestamp order, as for `estimators.edge()`.
        Intended for intraday bars in continuous trading.
    lags : int, default 1
        Newey-West lags for the standard errors.
    level : float, default 0.95
        Coverage level of `rho_hat_ci`.

    Returns
    -------
    EdgeDiagnostics

    Examples
    --------
    On simulated bars that satisfy the paper's assumptions (no order
    splitting), rho_hat is close to zero:

    >>> import numpy as np
    >>> from simulations import simulate_ohlc
    >>> bars = simulate_ohlc(n=5000, trades=100, spread=0.02, volatility=0.01,
    ...                      rng=np.random.default_rng(0))
    >>> d = edge_diagnostics(bars.Open, bars.High, bars.Low, bars.Close)
    >>> d.n_bars, d.n_moments, d.reliable
    (5000, 4999, True)
    >>> bool(d.rho_hat_ci[0] < 0 < d.rho_hat_ci[1])
    True
    """
    if not 0 < level < 1:
        raise ValueError(f"level must be in (0, 1), got {level}")
    m = edge_moments(open, high, low, close)
    n_bars = int(np.asarray(open).shape[0])
    n_moments = int(np.count_nonzero(np.isfinite(m.x1) & np.isfinite(m.x2)))

    rho = _rho_hat_from_moments(m.x1, m.x2)
    se = _rho_hat_se_from_moments(m.x1, m.x2, rho, lags=lags)
    z_crit = NormalDist().inv_cdf(0.5 + level / 2.0)
    ci = (rho - z_crit * se, rho + z_crit * se)
    reliable = bool(
        n_moments >= RELIABLE_MIN_MOMENTS
        and np.isfinite(se)
        and se <= RELIABLE_MAX_RHO_SE
    )
    return EdgeDiagnostics(
        spread=float(np.sqrt(np.maximum(m.s2, 0.0))),  # Eq. (26); NaN stays NaN
        s2=m.s2,
        spread_x1=_spread_from_x1(m.x1),
        rho_hat=rho,
        rho_hat_se=se,
        rho_hat_ci=ci,
        z_overid=_overid_z_from_moments(m.x1, m.x2, lags=lags),
        w2=m.w2,
        n_bars=n_bars,
        n_moments=n_moments,
        reliable=reliable,
    )
