"""Part B component contracts: paper arithmetic, author R and panel integration."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from estimate_crsp_monthly import (
    VARIANTS,
    complete_universe,
    estimate_packed,
    pack_months,
)
from estimators.edge_moments import edge_moments
from estimators.monthly_batch import (
    ALL_METHODS,
    COMPONENT_METHODS,
    METHODS,
    estimate_batch,
)

REF = Path(__file__).parent / "reference_bidask"
HAND = np.array([[0, 4, -2, 2], [3, 5, -1, 1], [0, 3, -3, -1], [-2, 2, -4, 1]])


def hand_prices():
    """Log prices are in percent; all opens/closes are interior, po=pc=2."""
    return np.exp(HAND / 100)[None]


@pytest.mark.parametrize(
    "method,squared",
    [
        ("ohl", 16 / 3),
        ("chl", -8 / 9),
        ("ohlc", 8 / 3),
        ("chlo", -32 / 9),
    ],
)
def test_hand_derived_monthly_components(method, squared):
    """Table 1 means: OHL=(8,0,8), CHL=(-4,-8,4)/3,
    OHLC=(4,0,4), CHLO=(-16,-8,-8)/3, all in percent squared.
    Negative monthly squared values are valid zero spreads, not missing.
    """
    r = estimate_batch(hand_prices(), np.ones((1, 4), bool))
    s2 = squared * 1e-4
    assert r[method + "_s2"][0] == pytest.approx(s2, abs=1e-15)
    assert r[method][0] == pytest.approx(np.sqrt(max(s2, 0)), abs=1e-12)
    assert r[method + "_signed"][0] == pytest.approx(np.sign(s2) * np.sqrt(abs(s2)))
    assert r[method + "_negative"][0] == (s2 < 0)
    assert r[method + "_status"][0] == "ok"
    assert r[method + "_pairs"][0] == 3


@pytest.mark.parametrize("case", pd.read_csv(REF / "component_expected.csv")["case"])
def test_components_against_pinned_author_r(case):
    """Independent R oracle includes partial/all missing opens and degeneracy."""
    d = pd.read_csv(REF / "monthly_inputs.csv")
    p = d.loc[d["case"].eq(case)].sort_values("position")
    prices = p[["open", "high", "low", "close"]].to_numpy()[None]
    r = estimate_batch(prices, np.ones(prices.shape[:2], bool))
    expected = pd.read_csv(REF / "component_expected.csv").set_index("case").loc[case]
    for m in COMPONENT_METHODS:
        # Squared quantities avoid ill-conditioned signed roots near exact zero.
        oracle = expected[m + "_signed"]
        np.testing.assert_allclose(
            r[m + "_s2"][0],
            oracle * abs(oracle),
            atol=1e-14,
            rtol=1e-10,
            equal_nan=True,
        )
        if np.isfinite(oracle) and abs(oracle) > 1e-7:
            assert r[m + "_signed"][0] == pytest.approx(oracle, abs=1e-12, rel=1e-10)


def test_missing_opens_do_not_remove_chl_or_invent_other_components():
    """CHL uses only HLC; no EDGE-wide validity mask may hide it."""
    p = hand_prices()
    full = estimate_batch(p, np.ones((1, 4), bool))
    p[:, :, 0] = np.nan
    r = estimate_batch(p, np.ones((1, 4), bool))
    assert r["chl_s2"][0] == full["chl_s2"][0]
    assert r["chl_status"][0] == "ok"
    for m in ["edge", "ohl", "ohlc", "chlo"]:
        assert np.isnan(r[m][0])
        assert r[m + "_status"][0] == "missing_open"
    assert not r["common_sample_8"][0]


@pytest.mark.parametrize("range_at_start", [True, False])
def test_components_check_only_their_own_probability(range_at_start):
    """Moving flat bars identify only one side; the other side must stay missing."""
    logs = np.repeat(np.arange(4.0)[:, None], 4, axis=1)
    # A range only on the first bar identifies pc; only on the last identifies po.
    index = 0 if range_at_start else -1
    logs[index, 1] += 1
    logs[index, 2] -= 1
    r = estimate_batch(np.exp(logs / 100)[None], np.ones((1, 4), bool))
    available = ["chl", "chlo"] if range_at_start else ["ohl", "ohlc"]
    for m in COMPONENT_METHODS:
        assert np.isfinite(r[m][0]) == (m in available)
        assert r[m + "_status"][0] == ("ok" if m in available else "degenerate_prices")
    assert np.isnan(r["edge"][0])


def test_partial_opens_keep_separate_expectations_for_chlo():
    """Deleting the first usable open leaves r5=-1,-1, r4=1,-1,-1.

    In percent-squared units: -4*(1 - (-1)*(-1/3)) = -8/3.
    Averaging demeaned r5*r4 instead would give zero, losing this correction.
    """
    p = hand_prices()
    p[0, 1, 0] = np.nan
    r = estimate_batch(p, np.ones((1, 4), bool))
    assert r["chlo_s2"][0] == pytest.approx(-8 / 3 * 1e-4, abs=1e-15)
    assert r["chlo_pairs"][0] == 2
    assert r["chlo_status"][0] == "ok"


def test_complete_data_matches_part_a_component_series():
    """Cross-check Part A where complete-data moment aggregation is equivalent."""
    rng = np.random.default_rng(32801)
    prices = np.exp(rng.normal(0, 0.03, (50, 21, 4)))
    prices[:, :, 1] = prices.max(axis=2)
    prices[:, :, 2] = prices.min(axis=2)
    r = estimate_batch(prices, np.ones(prices.shape[:2], bool))
    for i, p in enumerate(prices):
        moments = edge_moments(*p.T)
        for m in COMPONENT_METHODS:
            assert r[m + "_s2"][i] == pytest.approx(
                np.nanmean(getattr(moments, m)), abs=1e-14, rel=1e-10
            )


def test_gap_mask_uses_pooled_surviving_component_moments():
    """Keeping t=1,3 in HAND gives (OHL,CHL,OHLC,CHLO)=(8,0,4,-4)."""
    r = estimate_batch(
        hand_prices(),
        np.ones((1, 4), bool),
        adjacent=np.array([[False, True, False, True]]),
    )
    for m, squared in zip(COMPONENT_METHODS, [8, 0, 4, -4]):
        assert r[m + "_s2"][0] == pytest.approx(squared * 1e-4, abs=1e-15)
        assert r[m + "_pairs"][0] == 2


def test_component_boundary_ownership_and_padding():
    """Previous rows supply lags, never older moments; trailing padding is inert."""
    p = np.concatenate([hand_prices()[:, :1] * 1.5, hand_prices()], axis=1)
    current = np.array([[False, False, True, True, True]])
    r = estimate_batch(p, current, boundary=True)
    ref = estimate_batch(hand_prices(), np.ones((1, 4), bool))
    padded = np.pad(p, ((0, 0), (0, 4), (0, 0)), constant_values=np.nan)
    padded_mask = np.pad(current, ((0, 0), (0, 4)), constant_values=False)
    scaled = estimate_batch(padded * 7, padded_mask, boundary=True)
    for m in COMPONENT_METHODS:
        np.testing.assert_allclose(r[m + "_s2"], ref[m + "_s2"], atol=1e-15)
        np.testing.assert_allclose(scaled[m + "_s2"], ref[m + "_s2"], atol=1e-15)


def test_component_panel_schema_factors_and_missing_months(tmp_path):
    """All four variants survive packing/Parquet, with explicit failed-month flags."""
    d = pd.DataFrame(hand_prices()[0], columns=["open", "high", "low", "close"])
    d["date"] = pd.to_datetime(["1993-04-30", "1993-05-03", "1993-05-04", "1993-05-06"])
    d["month"] = d.date.dt.to_period("M").dt.to_timestamp("M")
    d = d.assign(
        permno=10001, price_factor=1.0, exchange_code=1, cusip="00123456", ticker="TEST"
    )
    calendar = pd.bdate_range("1993-04-30", "1993-05-06")
    result = estimate_packed(pack_months(d, calendar=calendar))
    split = d.copy()
    split.loc[:1, ["open", "high", "low", "close"]] *= 2
    split.loc[:1, "price_factor"] = 2
    adjusted = estimate_packed(pack_months(split, calendar=calendar))
    for prefix in ["", "boundary_", "gap_"]:
        for m in COMPONENT_METHODS:
            np.testing.assert_allclose(
                result[prefix + m], adjusted[prefix + m], equal_nan=True, atol=1e-12
            )
    d.loc[1, "price_factor"] = 0
    invalid = estimate_packed(pack_months(d, calendar=calendar))
    for prefix in ["", "boundary_", "gap_"]:
        for m in ALL_METHODS:
            assert invalid[prefix + m].isna().all()
            assert invalid[prefix + m + "_status"].item() == "invalid_price_factor"
        assert not invalid[prefix + "common_sample_8"].item()
    for m in COMPONENT_METHODS:
        np.testing.assert_array_equal(invalid["raw_" + m], result["raw_" + m])
    month = pd.Timestamp("1993-05-31")
    coverage = pd.DataFrame(
        dict(
            permno=[10001, 10002],
            month=month,
            n_sample=[3, 10],
            n_hlc=[3, 0],
            n_ohlc=[3, 0],
        )
    )
    size = pd.DataFrame(dict(permno=[10001, 10002], month=month, market_cap=1000.0))
    panel = complete_universe(result, coverage, size)
    path = tmp_path / "components.parquet"
    panel.to_parquet(path, index=False)
    saved = pd.read_parquet(path)
    for prefix in VARIANTS:
        for m in COMPONENT_METHODS:
            assert saved.loc[1, prefix + m + "_status"] == "no_clean_rows"
            assert np.isnan(saved.loc[1, prefix + m])
        np.testing.assert_array_equal(
            saved[prefix + "common_sample"],
            np.isfinite(saved[[prefix + m for m in METHODS]]).all(axis=1),
        )
        np.testing.assert_array_equal(
            saved[prefix + "common_sample_8"],
            np.isfinite(saved[[prefix + m for m in ALL_METHODS]]).all(axis=1),
        )
