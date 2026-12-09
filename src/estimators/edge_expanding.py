"""
Expanding-window EDGE.

The value at bar t is ``edge()`` on bars 0..t: the same equations as
edge_moments.py, with every expectation, probability and variance taken
over periods 1..t. It uses the window machinery of edge_rolling.py (see its
docstring for how the window statistics are formed); an expanding window
starts at bar 0, whose stored period is empty, so nothing is left out.

The tests check every value against ``edge()`` on the same bars, which the
bidask package's ``edge()`` (the oracle) checks in turn. They compare with
bidask's own ``edge_expanding`` on complete data only: with missing prices,
bidask's ``edge_expanding`` does not equal its ``edge()`` on the same bars,
and this module follows ``edge()`` (src/tests/test_edge_vs_bidask.py).

Provenance: first ported from bidask (7817065, credited in 8fbdb9b), now
written from the paper's equations. bidask is (c) 2024 Emanuele Guidotti,
MIT License; see LICENSE-bidask.txt in this folder.
"""

import numpy as np
import pandas as pd

from .edge_moments import _period_terms
from .edge_rolling import _ohlc_columns, _window_spreads


def edge_expanding(
    df: pd.DataFrame, min_periods: int = 1, sign: bool = False
) -> pd.Series:
    """
    Expanding Estimates of Bid-Ask Spreads from Open, High, Low, and Close Prices

    Implements an expanding window calculation of the efficient estimator of bid-ask spreads
    from open, high, low, and close prices described in Ardia, Guidotti, & Kroencke (JFE, 2024):
    https://doi.org/10.1016/j.jfineco.2024.103916

    The value at bar t is ``edge()`` on bars 0..t.

    Parameters
    ----------
    - `df` : pd.DataFrame
        DataFrame with columns 'open', 'high', 'low', 'close' (case-insensitive).
    - `min_periods` : int
        Minimum number of observations in window required to have a value; otherwise, result is `np.nan`.
    - `sign` : bool, default False
        Whether to return signed estimates.

    Returns
    -------
    pd.Series
        A pandas Series of expanding spread estimates. A value of 0.01 corresponds to a spread of 1%.
    """
    terms = _period_terms(*_ohlc_columns(df))
    index = df.index
    bars = pd.Series(1.0, index=index).expanding(min_periods=min_periods).sum()

    def window_sum(x: np.ndarray) -> np.ndarray:
        return pd.Series(x, index=index).expanding(min_periods=0).sum().to_numpy()

    spreads = _window_spreads(terms, window_sum, sign)
    spreads[bars.isna().to_numpy()] = np.nan
    return pd.Series(spreads, index=index)
