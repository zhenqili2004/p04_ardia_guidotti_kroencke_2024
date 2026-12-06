"""Pin the published Table 2 CSV against the pre-registered paper values.

The test does **not** run a Monte Carlo of its own — it loads
``_output/simulations/table2.csv`` (produced by ``task_table2`` /
``src/simulations/table2.py``) and compares every ``(panel, spread,
estimator)`` cell against ``src/simulations/paper_values.py`` within the
pre-registered tolerance. The reported numbers are therefore exactly
the tested numbers (Jimmy's PR #19 review, item 3).

``dodo.py``'s ``task_run_pytest`` lists ``table2.csv`` as a ``file_dep``
so ``doit`` rebuilds it before pytest. The CI workflow does the same
build step before invoking pytest. If the CSV is missing, this module
emits one ``skip`` — not a failure — with a message pointing at how to
build it, mirroring ``test_extension/test_verdicts.py``.

Two supported configurations, both pre-registered in ``cf4f2bf``
(Weijie's PR #19 review, item 2):

- ``TRIALS_DEFAULT = 2_000`` (the CI default, written by a bare
  ``python src/simulations/table2.py``): tested against
  ``MEAN_ABS_TOL_FAST = 0.002`` and ``SD_REL_TOL_FAST = 0.35``.
- ``TRIALS_FULL = 10_000`` (the paper's design, written by
  ``python src/simulations/table2.py --full``): tested against the
  stricter ``MEAN_ABS_TOL = 0.001`` and ``SD_REL_TOL = 0.25``.

The CSV carries ``n_trials`` and ``seed``; the fixture picks the
tolerance pair based on ``n_trials`` and rejects any other value with a
clear message. A separate lightweight unit test
(``test_tolerance_selector_picks_preregistered_pair``) covers the
selection logic on constructed frames so this invariant is checked
even when CI only builds the default-size CSV.
"""

from pathlib import Path

import pandas as pd
import pytest

from settings import config
from simulations.paper_values import (
    MEAN_ABS_TOL,
    MEAN_ABS_TOL_FAST,
    SD_REL_TOL,
    SD_REL_TOL_FAST,
    SPREADS,
    TABLE2_ESTIMATORS,
    TABLE2_PANEL_A,
    TABLE2_PANEL_B,
    TRIALS_DEFAULT,
    TRIALS_FULL,
)

_TABLE2_CSV = Path(str(config("OUTPUT_DIR"))) / "simulations" / "table2.csv"
_EXPECTED_SEED = 2024
_EXPECTED_ROWS = 2 * len(SPREADS) * len(TABLE2_ESTIMATORS)  # 2 panels x 5 x 8 = 80

# Pre-registered tolerance pairs by trial count. Values live in
# paper_values.py and are frozen from cf4f2bf.
_TOLERANCE_BY_N_TRIALS = {
    TRIALS_DEFAULT: (MEAN_ABS_TOL_FAST, SD_REL_TOL_FAST),
    TRIALS_FULL: (MEAN_ABS_TOL, SD_REL_TOL),
}


def _tolerances_for(n_trials: int) -> tuple[float, float]:
    """Return the (mean_abs_tol, sd_rel_tol) pair registered for n_trials.

    Only the two pre-registered trial counts are supported. Any other
    value is an error, not a silent fallback — if we start running a
    third sample size, that sample size needs its own tolerance entry
    in ``paper_values.py`` set BEFORE the run, per the rubric's
    "fix the tolerance before you see your results" rule.
    """
    try:
        return _TOLERANCE_BY_N_TRIALS[n_trials]
    except KeyError:
        raise ValueError(
            f"No pre-registered tolerance for n_trials={n_trials}. "
            f"Supported: {sorted(_TOLERANCE_BY_N_TRIALS)}. "
            "Add a new tolerance entry to paper_values.py in its own "
            "commit before running a new sample size."
        )


@pytest.fixture(scope="module")
def results_and_tolerances() -> tuple[pd.DataFrame, float, float, int]:
    """Load the published Table 2 CSV and pick the matching tolerances.

    Build the CSV with ``python src/simulations/table2.py`` (default,
    2,000 trials, ~40 s) or ``python src/simulations/table2.py --full``
    (10,000 trials, ~10 min), or ``doit table2`` (invokes the default).
    """
    if not _TABLE2_CSV.exists():
        pytest.skip(
            f"{_TABLE2_CSV} not built; run `python src/simulations/table2.py` "
            "or `doit table2` first."
        )
    df = pd.read_csv(_TABLE2_CSV)
    required = {"panel", "spread", "estimator", "mean", "sd", "n_valid",
                "n_trials", "seed"}
    missing = required - set(df.columns)
    assert not missing, (
        f"{_TABLE2_CSV.name} is missing expected columns {missing}; "
        "rebuild it against the current src/simulations/table2.py"
    )

    # Coverage: exactly 80 cells, finite mean/sd, n_valid matches n_trials
    # (Weijie's PR #19 review suggestion on explicit coverage checks).
    assert len(df) == _EXPECTED_ROWS, (
        f"table2.csv has {len(df)} rows, expected {_EXPECTED_ROWS} "
        f"(2 panels x {len(SPREADS)} spreads x {len(TABLE2_ESTIMATORS)} "
        "estimators). Rebuild."
    )
    assert df[["mean", "sd"]].apply(pd.Series.notna).all().all(), (
        "table2.csv has non-finite mean or sd values; the summarise "
        "step should not silently drop undefined estimators."
    )

    # One seed and one n_trials per build.
    seed_values = df["seed"].unique()
    n_trials_values = df["n_trials"].unique()
    assert len(seed_values) == 1 and seed_values[0] == _EXPECTED_SEED, (
        f"table2.csv built with seed={seed_values}, expected {_EXPECTED_SEED}. "
        "Rebuild with default settings."
    )
    assert len(n_trials_values) == 1, (
        f"table2.csv has mixed n_trials={n_trials_values}; expected a "
        "single value across all cells."
    )
    n_trials = int(n_trials_values[0])
    mean_tol, sd_tol = _tolerances_for(n_trials)

    # Under the default policy, every cell should have exactly n_trials
    # non-NaN estimates. If not, the summarise step quietly handled an
    # undefined estimator and we want to see it.
    bad = df[df["n_valid"] != n_trials]
    assert bad.empty, (
        f"n_valid != n_trials in {len(bad)} cell(s): "
        f"{bad[['panel', 'spread', 'estimator', 'n_valid']].to_dict('records')[:5]}"
        + ("..." if len(bad) > 5 else "")
    )

    return df, mean_tol, sd_tol, n_trials


def _paper_cell(panel: str, spread: float, estimator: str) -> tuple[float, float]:
    panel_dict = TABLE2_PANEL_A if panel == "A" else TABLE2_PANEL_B
    return panel_dict[spread][estimator]


def _cells():
    """Every (panel, spread, estimator) cell in Table 2."""
    for panel in ("A", "B"):
        for spread in SPREADS:
            for estimator in TABLE2_ESTIMATORS:
                yield pytest.param(
                    panel, spread, estimator,
                    id=f"{panel}-{spread:.3f}-{estimator}",
                )


@pytest.mark.parametrize("panel,spread,estimator", list(_cells()))
def test_mean_within_tolerance(results_and_tolerances, panel, spread, estimator):
    """Published mean matches the paper within the registered absolute tolerance."""
    results, mean_tol, _sd_tol, _n_trials = results_and_tolerances
    row = results[
        (results.panel == panel)
        & (results.spread == spread)
        & (results.estimator == estimator)
    ].iloc[0]
    ours_mean = row["mean"] / 100  # table2.csv emits percent; tolerance is proportion
    paper_mean = _paper_cell(panel, spread, estimator)[0] / 100
    assert abs(ours_mean - paper_mean) <= mean_tol, (
        f"Panel {panel}, S={spread:.3f}, {estimator}: "
        f"mean {ours_mean*100:.3f}% vs paper {paper_mean*100:.3f}%, "
        f"diff {(ours_mean - paper_mean)*1e4:+.1f} bps > "
        f"{mean_tol*1e4:.0f} bps tolerance"
    )


@pytest.mark.parametrize("panel,spread,estimator", list(_cells()))
def test_sd_within_relative_tolerance(results_and_tolerances, panel, spread, estimator):
    """Published sd matches the paper within the registered relative tolerance."""
    results, _mean_tol, sd_tol, _n_trials = results_and_tolerances
    row = results[
        (results.panel == panel)
        & (results.spread == spread)
        & (results.estimator == estimator)
    ].iloc[0]
    ours_sd = row["sd"]
    paper_sd = _paper_cell(panel, spread, estimator)[1]
    if paper_sd == 0:
        assert ours_sd == pytest.approx(0, abs=1e-6)
        return
    rel = abs(ours_sd - paper_sd) / paper_sd
    assert rel <= sd_tol, (
        f"Panel {panel}, S={spread:.3f}, {estimator}: "
        f"sd {ours_sd:.3f}% vs paper {paper_sd:.3f}%, "
        f"rel diff {rel:.2%} > {sd_tol:.0%} tolerance"
    )


# ---------------------------------------------------------------------------
# Lightweight coverage of the tolerance-selection logic itself. Runs on
# constructed frames so CI doesn't need to build the --full CSV
# (Weijie's PR #19 review item 2: "add lightweight coverage of the two
# validation paths using small constructed result frames; CI need not
# run a 10,000-trial simulation").
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "n_trials,expected_mean_tol,expected_sd_tol",
    [
        (TRIALS_DEFAULT, MEAN_ABS_TOL_FAST, SD_REL_TOL_FAST),
        (TRIALS_FULL, MEAN_ABS_TOL, SD_REL_TOL),
    ],
    ids=["default-2000", "full-10000"],
)
def test_tolerance_selector_picks_preregistered_pair(
    n_trials, expected_mean_tol, expected_sd_tol
):
    """Both supported n_trials map to the pair registered for them."""
    mean_tol, sd_tol = _tolerances_for(n_trials)
    assert mean_tol == expected_mean_tol
    assert sd_tol == expected_sd_tol


def test_tolerance_selector_rejects_unregistered_n_trials():
    """Any n_trials outside the pre-registered set is an error, not a fallback.

    Rubric: new sample sizes need their own tolerance entry committed
    BEFORE the run. Silent fallback to the closest registered pair
    would violate "fix the tolerance before you see your results".
    """
    with pytest.raises(ValueError, match="No pre-registered tolerance"):
        _tolerances_for(5_000)
