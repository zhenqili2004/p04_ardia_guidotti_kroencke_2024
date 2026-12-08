"""
Corwin & Schultz (2012) high-low bid-ask spread estimator.

Reference
---------
Corwin, S.A., Schultz, P. (2012). "A Simple Way to Estimate Bid-Ask Spreads
from Daily High and Low Prices." *Journal of Finance*, 67(2), 719-760.
https://doi.org/10.1111/j.1540-6261.2012.01729.x

Reviewed as a benchmark in:
    Ardia, D., Guidotti, E., Kroencke, T.A. (2024). *JFE*, 161, 103916.
    https://doi.org/10.1016/j.jfineco.2024.103916

Formula
-------
For each two-day window (day t, day t+1), define:

    β_t = [ln(H_t   / L_t  )]² + [ln(H_{t+1} / L_{t+1})]²
    γ_t = [ln( max(H_t, H_{t+1}) / min(L_t, L_{t+1}) )]²

    α_t = ( sqrt(2 β_t) - sqrt(β_t) ) / (3 - 2√2) - sqrt( γ_t / (3 - 2√2) )

    S_t = 2 (e^{α_t} - 1) / (1 + e^{α_t})      ≈ α_t        for small α_t

The sample spread is the mean of S_t over all valid two-day windows.
Ardia, Guidotti & Kroencke (2024, JFE §3.2 and Table 2 caption) apply the
non-negativity transformation (Eq. 26) to the final estimate only; clipping
each two-day S_t before averaging (the older CS 2012 footnote 10 variant,
which bidask's reference `cs.R` exposes as ``method = "CS2"``) biases the
mean upward when some windows are negative. The two orderings produce
materially different numbers (on the paper's Table 2 Panel A design: ~1.03%
vs ~1.75%). The caller — the Monte Carlo pipeline — is expected to apply
``paper_spread`` (``max(0, ·)``) to the returned mean. ``clip_negative=True``
restores the per-window behaviour; the default is now ``False``.

The output is a proportional spread (0.01 = 1%).

Overnight-return adjustment (CS Section 4) is not applied by default — set
`overnight_adjust=True` to shift day t+1 by the overnight return inferred
from close_t vs. {low_{t+1}, high_{t+1}}. The shift is applied in **log
prices**, inside each two-day window only (day t+1's log high and low are
shifted by the gap for the (t, t+1) window; the same day plays "day t" in
window (t+1, t+2) with its original log range). This matches bidask's
``r/R/cs.R`` and Part B's ``monthly_batch.py``.

An earlier revision shifted price levels in place on the input arrays, so
the shift from window (t, t+1) leaked into window (t+1, t+2); @jjzhang98
caught this in PR #19 review and provided the Panel B diagnostic that
pinned it. The regression test lives in
``test_corwin_schultz_overnight_does_not_mutate_day_t``.

This implementation keeps a uniform signature `(open, high, low, close)` so
it is drop-in interchangeable with `edge()` for Monte Carlo comparisons.
Only `high` and `low` (plus `close` if `overnight_adjust=True`) are used.
"""

from typing import Any

import numpy as np

_K = 3.0 - 2.0 * np.sqrt(2.0)  # = 3 - 2√2
# See src/estimators/edge.py for why `_Vec` is Any rather than a precise union.
_Vec = Any


def corwin_schultz(
    open: _Vec,
    high: _Vec,
    low: _Vec,
    close: _Vec,
    overnight_adjust: bool = False,
    clip_negative: bool = False,
) -> float:
    """
    Corwin-Schultz (2012) effective bid-ask spread estimator from high-low.

    Parameters
    ----------
    open : array-like
        Unused; present for signature compatibility.
    high, low : array-like
        High and low prices in ascending timestamp order. Length >= 2.
    close : array-like
        Close prices; only used when `overnight_adjust=True`.
    overnight_adjust : bool, default False
        If True, apply the CS (2012, Section 4) overnight-gap correction
        in **log** prices, inside each two-day window: shift day t+1's
        log high and log low by ``gap = max(0, log c_t - log h_{t+1}) +
        min(0, log c_t - log l_{t+1})``. Beta uses the unshifted daily
        log ranges; gamma uses the shifted log high/low of day t+1
        combined with the unshifted log high/low of day t. Matches the
        author R implementation (``r/R/cs.R`` of the ``bidask`` repo).
    clip_negative : bool, default False
        If True, two-day spread estimates with α < 0 are set to 0 before
        averaging (the older CS 2012 footnote 10 variant). The default is
        the paper's (Ardia-Guidotti-Kroencke 2024) convention: keep the
        signed two-day values, average them, and let the caller apply
        ``max(0, ·)`` to the mean.

    Returns
    -------
    float
        Proportional spread estimate (0.01 = 1%). Under the default
        (``clip_negative=False``), the returned value is the mean of the
        signed two-day estimates — callers that want the paper's reported
        spread should wrap it with ``max(0, ·)``. NaN if fewer than 2
        observations or if no valid two-day windows remain.
    """
    # open accepted for signature compatibility with edge() / roll() /
    # abdi_ranaldo(); Corwin-Schultz (2012) uses only high, low (and close
    # when overnight_adjust=True).
    del open

    h_arr = np.asarray(high, dtype=float)
    l_arr = np.asarray(low, dtype=float)
    c_arr = np.asarray(close, dtype=float)
    nobs = h_arr.shape[0]
    if l_arr.shape[0] != nobs or c_arr.shape[0] != nobs:
        raise ValueError("high, low, close must have the same length")
    if nobs < 2:
        return np.nan

    with np.errstate(invalid="ignore", divide="ignore"):
        lh = np.log(h_arr)
        ll = np.log(l_arr)
        lc = np.log(c_arr)

    # Per-window inputs. Day t+1's log high/low are shifted inside this
    # window only — unlike an in-place shift on lh/ll, the same day's
    # original values play "day t" when it is used in the (t+1, t+2) window.
    lh_t, lh_tp1 = lh[:-1], lh[1:]
    ll_t, ll_tp1 = ll[:-1], ll[1:]
    lc_t = lc[:-1]

    if overnight_adjust:
        gap = np.maximum(0.0, lc_t - lh_tp1) + np.minimum(0.0, lc_t - ll_tp1)
    else:
        gap = np.zeros(nobs - 1)
    ah_tp1 = lh_tp1 + gap          # shifted log high of day t+1
    al_tp1 = ll_tp1 + gap          # shifted log low of day t+1

    # β_t: sum of two one-day squared log-ranges, always unshifted.
    # Shifting in log space preserves h - l, so the shifted and unshifted
    # daily ranges coincide; writing the unshifted form keeps the parallel
    # to cs.R explicit.
    beta = (lh_t - ll_t) ** 2 + (lh_tp1 - ll_tp1) ** 2
    # γ_t: squared log-range over the two-day window, using the shifted
    # day-t+1 high/low combined with the unshifted day-t high/low.
    gamma = (np.maximum(ah_tp1, lh_t) - np.minimum(al_tp1, ll_t)) ** 2

    with np.errstate(invalid="ignore", divide="ignore"):
        alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / _K - np.sqrt(gamma / _K)
        # Two-day spread estimate (CS eq. 14)
        s_t = 2.0 * (np.exp(alpha) - 1.0) / (1.0 + np.exp(alpha))

    if clip_negative:
        s_t = np.where(s_t < 0, 0.0, s_t)

    valid = np.isfinite(s_t)
    if not valid.any():
        return np.nan
    return float(np.mean(s_t[valid]))
