"""
Diagnostics built on EDGE's two moment conditions.

Functions
---------
- `rho_hat`: an OHLC-only estimate of order-flow (trade-sign)
  autocorrelation, rho_hat = 1 - mean(x2) / mean(x1).
- `spread_x1`: a spread estimate that order splitting does not bias,
  sqrt(max(mean(x1), 0)).
- `overid_z`: EDGE's over-identification test, z = mean(x1 - x2) / SE.
  Under the paper's assumptions both moments have the same mean, so a large
  |z| says they disagree, which is what order splitting does.
- `newey_west_se`: the standard error of a sample mean, Newey-West with
  Bartlett weights.
- `edge_diagnostics`: all of the above, plus EDGE itself and a `reliable`
  flag, from one call.

Why it works
------------
x1 = (OHL + CHL) / 2 pairs the open, and the previous close, each with the
bar's bounce-free midrange eta = (high + low) / 2. x2 = (OHLC + CHLO) / 2
pairs the previous close with the next open, which are neighbouring trades.
With many trades per bar,

    E[x1] ~ S^2,    E[x2] ~ (1 - rho_b) S^2,

where rho_b = E[D_open,t * D_close,t-1] is the correlation between the trade
signs on either side of a bar boundary (rho_b = rho when those two trades
are adjacent; about rho ** gap when unobserved trades sit between them).
Hence rho_hat estimates rho_b, and x1 alone still estimates S^2.

Standard errors
---------------
Moment t uses bars t-1 and t, so neighbouring moments share a bar and are
correlated; standard errors therefore use Newey-West with one lag by
default. The standard error of rho_hat comes from the delta method:

    SE(rho_hat) = SE_NW(mean of d_t - rho_hat * x1_t) / mean(x1),
    with d_t = x1_t - x2_t.

When to use it, and when not
----------------------------
- Intended for intraday bars during continuous trading, with many trades
  per bar. See the README's Extension section for the simulation evidence.
- Not for U.S. daily bars: their open and close are set in auctions. An
  auction price carries no bid-ask bounce, which removes the term that
  identifies rho; EDGE is then biased too (about S / sqrt(2) with an opening
  auction).
- It cannot detect informed trading. Permanent price impact shrinks both
  moments by the same factor (1 - alpha), so rho_hat stays near zero while
  EDGE measures sqrt(effective spread x realized spread).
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


@dataclass(frozen=True)
class EdgeDiagnostics:
    """
    Summary returned by `edge_diagnostics`.

    Attributes
    ----------
    spread : float
        EDGE, sqrt(|S_hat^2|), the same value as `estimators.edge()`.
    spread_x1 : float
        sqrt(max(mean(x1), 0)): the spread from x1 alone, which order
        splitting does not bias.
    rho_hat : float
        1 - mean(x2) / mean(x1). NaN if mean(x1) is not positive.
    rho_hat_se : float
        Delta-method Newey-West standard error of `rho_hat`.
    rho_hat_ci : tuple of float
        Normal-approximation interval for rho_b at the requested level.
    z_overid : float
        mean(x1 - x2) / SE_NW(x1 - x2); tests rho_b = 0.
    w2 : float
        EDGE's weight on mean(x2). Under order splitting EDGE's squared
        spread is about (1 - w2 * rho_b) * S^2.
    n_bars : int
        Number of input bars.
    reliable : bool
        True if n_bars >= RELIABLE_MIN_BARS and
        rho_hat_se <= RELIABLE_MAX_RHO_SE. This checks statistical precision
        only; it cannot detect auctions, a tick grid, or informed trading.
    """

    spread: float
    spread_x1: float
    rho_hat: float
    rho_hat_se: float
    rho_hat_ci: tuple[float, float]
    z_overid: float
    w2: float
    n_bars: int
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
    conditions. It estimates rho_b, the sign correlation of the trades on
    either side of a bar boundary (see the module docstring for when that
    equals the trade-to-trade autocorrelation). It is not clipped to
    [-1, 1]. For its standard error use `edge_diagnostics`.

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

    sqrt(max(mean(x1), 0)). x1 compares the open and the previous close with
    the bounce-free midrange, so, unlike EDGE, it is not biased downward by
    order splitting (autocorrelated trade signs). It is noisier than EDGE
    when the paper's assumptions hold. A value of 0.01 is a spread of 1%.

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

    z = mean(x1 - x2) / SE_NW(x1 - x2). Under the paper's assumptions both
    moments estimate S^2, so z is approximately standard normal; with
    order splitting (rho_b > 0) mean(x2) is smaller and z is positive.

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

    The `reliable` flag is True when there are at least RELIABLE_MIN_BARS
    bars and SE(rho_hat) <= RELIABLE_MAX_RHO_SE. It uses observable
    quantities only and checks statistical precision only: it cannot tell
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
    >>> d.n_bars, d.reliable
    (5000, True)
    >>> bool(d.rho_hat_ci[0] < 0 < d.rho_hat_ci[1])
    True
    """
    if not 0 < level < 1:
        raise ValueError(f"level must be in (0, 1), got {level}")
    m = edge_moments(open, high, low, close)
    n_bars = int(np.asarray(open).shape[0])

    rho = _rho_hat_from_moments(m.x1, m.x2)
    se = _rho_hat_se_from_moments(m.x1, m.x2, rho, lags=lags)
    z_crit = NormalDist().inv_cdf(0.5 + level / 2.0)
    ci = (rho - z_crit * se, rho + z_crit * se)
    reliable = bool(
        n_bars >= RELIABLE_MIN_BARS and np.isfinite(se) and se <= RELIABLE_MAX_RHO_SE
    )
    return EdgeDiagnostics(
        spread=float(np.sqrt(np.abs(m.s2))),  # as edge(), from the same moments
        spread_x1=_spread_from_x1(m.x1),
        rho_hat=rho,
        rho_hat_se=se,
        rho_hat_ci=ci,
        z_overid=_overid_z_from_moments(m.x1, m.x2, lags=lags),
        w2=m.w2,
        n_bars=n_bars,
        reliable=reliable,
    )
