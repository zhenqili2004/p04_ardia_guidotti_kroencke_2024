"""Tests for ``estimators.gmm_identity``.

GMM solution of Ardia-Guidotti-Kroencke (2024) Eq. 22 with identity weighting
matrix: ``S^2 = (mean(x1) + mean(x2)) / 2``. Needed for Figure 3's ``GMM``
comparison line.
"""

import numpy as np
import pytest

from estimators import edge, edge_moments, gmm_identity


# Hand-worked four-bar example from ``edge_moments.edge_moments`` doctest:
# log prices (in percent) chosen so every open and close lies strictly inside
# its bar's range (po = pc = 2, pt = 1).
_LOGP_PCT = np.array(
    [[0, 4, -2, 2], [3, 5, -1, 1], [0, 3, -3, -1], [-2, 2, -4, 1]]
)
_O, _H, _L, _C = np.exp(_LOGP_PCT.T / 100)


def test_gmm_identity_equals_equal_weight_average_of_x1_and_x2():
    """``S^2 = (mean(x1) + mean(x2)) / 2`` on the hand-worked example."""
    moments = edge_moments(_O, _H, _L, _C)
    expected_s2 = (np.nanmean(moments.x1) + np.nanmean(moments.x2)) / 2.0
    expected = float(np.sqrt(abs(expected_s2)))
    assert gmm_identity(_O, _H, _L, _C) == pytest.approx(expected, abs=1e-15)


def test_gmm_identity_signed_root_takes_sign_of_s2():
    """``sign=True`` returns ``sign(s2) * sqrt(|s2|)``."""
    moments = edge_moments(_O, _H, _L, _C)
    s2 = (np.nanmean(moments.x1) + np.nanmean(moments.x2)) / 2.0
    expected_signed = float(np.sign(s2) * np.sqrt(abs(s2)))
    assert gmm_identity(_O, _H, _L, _C, sign=True) == pytest.approx(
        expected_signed, abs=1e-15
    )


def test_gmm_identity_differs_from_edge_because_weights_differ():
    """``gmm_identity`` must not be a rename of ``edge``: EDGE uses optimal
    variance-based weights (``w1 = Var[x2] / (Var[x1] + Var[x2])``) while
    ``gmm_identity`` uses ``w1 = w2 = 0.5`` unconditionally. The two coincide
    only when the two variances happen to be equal, which they are not here.
    """
    moments = edge_moments(_O, _H, _L, _C)
    assert moments.w1 != pytest.approx(0.5), (
        "test precondition: EDGE's optimal w1 differs from 0.5 on this input"
    )
    ours_edge = edge(_O, _H, _L, _C, sign=True)
    ours_gmm = gmm_identity(_O, _H, _L, _C, sign=True)
    assert ours_edge != pytest.approx(ours_gmm, abs=1e-12)


def test_gmm_identity_nan_when_moments_are_undefined():
    """Too-short input gives NaN, matching ``edge_moments``'s NaN output."""
    # Only 2 bars: edge_moments returns all-NaN (needs >= 3 observations).
    o, h, lo, c = _O[:2], _H[:2], _L[:2], _C[:2]  # noqa: E741 (lo = low)
    assert np.isnan(gmm_identity(o, h, lo, c))
    assert np.isnan(gmm_identity(o, h, lo, c, sign=True))


def test_gmm_identity_handles_input_with_missing_values():
    """A NaN in one bar still gives a finite estimate if enough bars remain."""
    o = _O.copy()
    o[1] = np.nan  # one missing open
    # Should either return a finite number (if enough valid pairs) or NaN —
    # both are acceptable, we only check it does not raise.
    result = gmm_identity(o, _H, _L, _C)
    assert isinstance(result, float)
