"""
Rolling-window EDGE.

Each window's estimate is ``edge()`` on the bars in that window: the same
equations (see edge_moments.py), with every expectation, probability and
variance taken over the window. A window of bars t0..t1 holds the periods
t0+1..t1 (period t pairs bars t-1 and t), so the period stored at the
window's first bar is left out.

Window statistics
-----------------
pt, po, pc and the de-meaning means E[r] of Eq. (9) are window means of the
per-period terms from ``edge_moments._period_terms``. The moments x1 and x2
cannot be averaged as fixed series, because Eq. (9) de-means each first
factor with the window's own E[r] / E[tau], and pi_o, pi_c are the window's
own. With k_i = E[r_i] / E[tau], a = pi_o / 2 and b = pi_c / 2, Eqs. (9) and
(24) give

    x1_t = a r1 r2 - a k1 tau r2 + b r3 r4 - b k3 tau r4
    x2_t = a r1 r5 - a k1 tau r5 + b r5 r4 - b k5 tau r4

(r1..r5 as in edge_moments.py), that is x_t = sum_j c_j u_jt with window
constants c_j and per-period products u_jt. Then E[x] = sum_j c_j E[u_j],
E[x^2] = sum_jk c_j c_k E[u_j u_k] and Var[x] = E[x^2] - E[x]^2 are all built
from window means of per-period series, which rolling sums give for any
window. Round-off can leave E[x^2] - E[x]^2 slightly negative, or nonzero
in a window where only one period carries moments; the variance is then
set to 0, as edge_moments' two-pass variance gives. The weights, S^2 and
the undefined cases are those of edge_moments (``_weights``,
``_is_defined``).

The tests check every window against ``edge()`` on the same bars, which
the bidask package's ``edge()`` (the oracle) checks in turn. They compare
with bidask's own ``edge_rolling`` on complete data only: with missing
prices, bidask's ``edge_rolling`` does not equal its ``edge()`` on the same
window, and this module follows ``edge()`` (src/tests/test_edge_vs_bidask.py).

Provenance: first ported from bidask (7817065, credited in 8fbdb9b), now
written from the paper's equations as above. bidask is (c) 2024 Emanuele
Guidotti, MIT License; see LICENSE-bidask.txt in this folder.
"""

from typing import Callable

import numpy as np
import pandas as pd

from .edge_moments import _is_defined, _period_terms, _PeriodTerms, _weights

_WindowSum = Callable[[np.ndarray], np.ndarray]


def _ohlc_columns(df: pd.DataFrame) -> list[np.ndarray]:
    """The open, high, low and close columns of `df`, matched case-insensitively."""
    by_name = {str(col).lower(): col for col in df.columns}
    missing = [k for k in ("open", "high", "low", "close") if k not in by_name]
    if missing:
        raise KeyError(f"df has no column(s) {missing} (case-insensitive)")
    return [
        df[by_name[k]].to_numpy(dtype=float) for k in ("open", "high", "low", "close")
    ]


def _mean_and_var(
    terms: list[np.ndarray], coefs: list[np.ndarray], mean: Callable
) -> tuple[np.ndarray, np.ndarray]:
    """Window mean and variance of x_t = sum_j coefs[j] * terms[j][t]."""
    expected = sum(c * mean(u) for c, u in zip(coefs, terms))
    expected_sq = 0.0
    for j, (c_j, u_j) in enumerate(zip(coefs, terms)):
        for k in range(j, len(terms)):
            factor = 1.0 if k == j else 2.0
            expected_sq = expected_sq + factor * c_j * coefs[k] * mean(u_j * terms[k])
    return expected, expected_sq - expected**2


def _window_spreads(
    terms: _PeriodTerms, window_sum: _WindowSum, sign: bool
) -> np.ndarray:
    """EDGE in every window, given a function that sums a series over each window.

    `window_sum` receives a NaN-free per-period array and returns, for each
    window, the sum over the window's periods.
    """
    t = terms

    def mean(x: np.ndarray) -> np.ndarray:
        present = ~np.isnan(x)
        count = window_sum(present.astype(float))
        total = window_sum(np.where(present, x, 0.0))
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(count > 0.5, total / count, np.nan)

    # Block 4: probabilities and the number of periods with tau_t = 1.
    pt = mean(t.tau)
    po = mean(t.open_high) + mean(t.open_low)
    pc = mean(t.close_high) + mean(t.close_low)
    n_tau = window_sum((t.tau == 1).astype(float))

    with np.errstate(divide="ignore", invalid="ignore"):
        a, b = -4 / po, -4 / pc  # pi_o / 2, pi_c / 2
        # Block 5 (Eq. 9): the window's de-meaning constants E[r] / E[tau].
        k1, k3, k5 = mean(t.r1) / pt, mean(t.r3) / pt, mean(t.r5) / pt

        # Blocks 6-7: x1 and x2 as sums of window constants times per-period
        # products, over the periods where all six prices are present.
        def on_complete(x: np.ndarray) -> np.ndarray:
            return np.where(t.complete, x, np.nan)

        tau_r4 = on_complete(t.tau * t.r4)
        e1, v1 = _mean_and_var(
            [
                on_complete(t.r1 * t.r2),
                on_complete(t.tau * t.r2),
                on_complete(t.r3 * t.r4),
                tau_r4,
            ],
            [a, -a * k1, b, -b * k3],
            mean,
        )
        e2, v2 = _mean_and_var(
            [
                on_complete(t.r1 * t.r5),
                on_complete(t.tau * t.r5),
                on_complete(t.r5 * t.r4),
                tau_r4,
            ],
            [a, -a * k1, b, -b * k5],
            mean,
        )

        # A variance is not negative, and with one period it is exactly zero
        # (as edge_moments computes it); E[x^2] - E[x]^2 leaves round-off.
        single = window_sum(t.complete.astype(float)) < 1.5
        v1 = np.where(single, 0.0, np.maximum(v1, 0.0))
        v2 = np.where(single, 0.0, np.maximum(v2, 0.0))

        # Block 8: weights and S^2, NaN where EDGE is undefined.
        w1, w2 = _weights(v1, v2)
        s2 = np.where(_is_defined(n_tau, po, pc), w1 * e1 + w2 * e2, np.nan)

    root = np.sqrt(np.abs(s2))
    return np.sign(s2) * root if sign else root


def edge_rolling(
    df: pd.DataFrame, window: int, sign: bool = False, **kwargs
) -> pd.Series:
    """
    Rolling Estimates of Bid-Ask Spreads from Open, High, Low, and Close Prices

    Implements a rolling window calculation of the efficient estimator of bid-ask spreads
    from open, high, low, and close prices described in Ardia, Guidotti, & Kroencke (JFE, 2024):
    https://doi.org/10.1016/j.jfineco.2024.103916

    Each window's value is ``edge()`` on the bars in the window.

    Parameters
    ----------
    - `df` : pd.DataFrame
        DataFrame with columns 'open', 'high', 'low', 'close' (case-insensitive).
    - `window` : int, timedelta, str, offset, or BaseIndexer subclass
        Size of the moving window. For more information about this parameter, see
        https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.rolling.html
    - `sign` : bool, default False
        Whether to return signed estimates.
    - `kwargs` : dict, optional
        Additional keyword arguments to pass to the pandas rolling function
        (for example `step`, or `min_periods`, the number of bars a window
        needs to have a value). For more information about the rolling parameters, see
        https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.rolling.html

    Returns
    -------
    pd.Series
        A pandas Series of rolling spread estimates. A value of 0.01 corresponds to a spread of 1%.
    """
    terms = _period_terms(*_ohlc_columns(df))
    index = df.index

    # Windows with too few bars (pandas' own rule for `window`, `min_periods`).
    bars = pd.Series(1.0, index=index).rolling(window, **kwargs).sum()

    # The bar at which each window starts: its stored period is not in the window.
    inner = {**kwargs, "min_periods": 0}
    positions = pd.Series(np.arange(len(index), dtype=float), index=index)
    first = positions.rolling(window, **inner).min().to_numpy()
    has_first = ~np.isnan(first)
    first_bar = first[has_first].astype(int)

    def window_sum(x: np.ndarray) -> np.ndarray:
        total = pd.Series(x, index=index).rolling(window, **inner).sum().to_numpy()
        total[has_first] -= x[first_bar]
        return total

    spreads = _window_spreads(terms, window_sum, sign)
    spreads[bars.isna().to_numpy()] = np.nan
    return pd.Series(spreads, index=bars.index)
