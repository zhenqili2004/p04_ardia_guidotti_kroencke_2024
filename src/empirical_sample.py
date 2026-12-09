"""Eight-method sample for Table 3 and Figures 4-5 (AGK, JFE 2024).

The published captions (Table 3/Figure 4 p. 10; Figure 5 p. 11) require the
intersection of all eight finite estimates, including zeros; see also Section
5.1 and https://doi.org/10.1016/j.jfineco.2024.103916. The saved four-method
panel remains available for coverage diagnostics and the historical baseline.
"""

import numpy as np


TABLE3_METHODS = {
    "edge": "EDGE",
    "ohlc": "OHLC",
    "chlo": "CHLO",
    "ohl": "OHL",
    "chl": "CHL",
    "ar": "AR",
    "cs": "CS",
    "roll": "ROLL",
}


def table3_sample(panel):
    """Select the shared eight-method sample; reject stale Part B schemas/flags.

    Part B's flag must agree with the actual estimates. A missing component
    column is a stale cache, not permission to silently report four methods.
    Nonfinite HJ cannot be used as a benchmark. Final zero estimates are valid.
    """
    required = {*TABLE3_METHODS, "common_sample_8", "hj"}
    missing = required.difference(panel.columns)
    if missing:
        raise ValueError(
            f"Table 3 requires all eight estimators; missing columns: {sorted(missing)}. "
            "Rebuild the CRSP monthly estimates and matched panel."
        )
    finite = np.isfinite(panel[list(TABLE3_METHODS)].to_numpy(dtype=float)).all(axis=1)
    flag = panel.common_sample_8
    if flag.isna().any() or not flag.isin([True, False]).all():
        raise ValueError("common_sample_8 must contain nonmissing boolean values")
    if not np.array_equal(flag.to_numpy(dtype=bool), finite):
        raise ValueError("common_sample_8 disagrees with the eight finite estimates")
    sample = panel.loc[finite & np.isfinite(panel.hj)].copy()
    if (sample[[*TABLE3_METHODS, "hj"]] < 0).any().any():
        raise ValueError("Table 3 requires nonnegative final spreads")
    return sample.reset_index(drop=True)
