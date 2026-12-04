"""Pin the published Table 2 CSV against the pre-registered paper values.

The test does **not** run a Monte Carlo of its own — it loads
``_output/simulations/table2.csv`` (produced by ``task_table2`` /
``src/simulations/table2.py``) and compares every ``(panel, spread,
estimator)`` cell against ``src/simulations/paper_values.py`` within the
pre-registered ``MEAN_ABS_TOL`` / ``SD_REL_TOL``. The reported numbers
are therefore exactly the tested numbers (Jimmy's PR #19 review, item 3).

``dodo.py``'s ``task_run_pytest`` lists ``table2.csv`` as a ``file_dep``
so ``doit`` rebuilds it before pytest. The CI workflow does the same
build step before invoking pytest. If the CSV is missing, this module
emits one ``skip`` — not a failure — with a message pointing at how to
build it, mirroring ``test_extension/test_verdicts.py``.

The CSV also carries ``n_trials`` and ``seed`` so a stale build (for
example a developer re-ran with ``--full``) is rejected with a clear
assertion rather than silently comparing against a tolerance that was
sized for a different sample size.
"""

from pathlib import Path

import pandas as pd
import pytest

from settings import config
from simulations.paper_values import (
    MEAN_ABS_TOL_FAST,
    SD_REL_TOL_FAST,
    SPREADS,
    TABLE2_ESTIMATORS,
    TABLE2_PANEL_A,
    TABLE2_PANEL_B,
    TRIALS_DEFAULT,
)

_TABLE2_CSV = Path(str(config("OUTPUT_DIR"))) / "simulations" / "table2.csv"
_EXPECTED_SEED = 2024


@pytest.fixture(scope="module")
def results() -> pd.DataFrame:
    """Load the published Table 2 CSV; skip if it has not been built.

    Build it with ``python src/simulations/table2.py`` or ``doit
    task_table2`` (both take ~40 s with ``TRIALS_DEFAULT = 2_000``).
    """
    if not _TABLE2_CSV.exists():
        pytest.skip(
            f"{_TABLE2_CSV} not built; run `python src/simulations/table2.py` "
            "or `doit table2` first."
        )
    df = pd.read_csv(_TABLE2_CSV)
    required = {"panel", "spread", "estimator", "mean", "sd", "n_trials", "seed"}
    missing = required - set(df.columns)
    assert not missing, (
        f"{_TABLE2_CSV.name} is missing expected columns {missing}; "
        "rebuild it against the current src/simulations/table2.py"
    )
    # Reject stale CSVs built under different settings — the tolerances
    # in paper_values.py are sized for TRIALS_DEFAULT at seed=2024.
    n_trials_values = df["n_trials"].unique()
    seed_values = df["seed"].unique()
    assert len(n_trials_values) == 1 and n_trials_values[0] == TRIALS_DEFAULT, (
        f"table2.csv built with n_trials={n_trials_values}, expected "
        f"{TRIALS_DEFAULT}. Rebuild with default settings."
    )
    assert len(seed_values) == 1 and seed_values[0] == _EXPECTED_SEED, (
        f"table2.csv built with seed={seed_values}, expected {_EXPECTED_SEED}. "
        "Rebuild with default settings."
    )
    return df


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
def test_mean_within_tolerance(results, panel, spread, estimator):
    """Published mean matches the paper within MEAN_ABS_TOL_FAST (absolute).

    ``_FAST`` is the test's tolerance at ``TRIALS_DEFAULT = 2,000``;
    the stricter ``MEAN_ABS_TOL`` (10 bps) applies to ``--full`` runs.
    See ``paper_values.py`` docstring.
    """
    row = results[
        (results.panel == panel)
        & (results.spread == spread)
        & (results.estimator == estimator)
    ].iloc[0]
    ours_mean = row["mean"] / 100  # table2.csv emits percent; tolerance is proportion
    paper_mean = _paper_cell(panel, spread, estimator)[0] / 100
    assert abs(ours_mean - paper_mean) <= MEAN_ABS_TOL_FAST, (
        f"Panel {panel}, S={spread:.3f}, {estimator}: "
        f"mean {ours_mean*100:.3f}% vs paper {paper_mean*100:.3f}%, "
        f"diff {(ours_mean - paper_mean)*1e4:+.1f} bps > "
        f"{MEAN_ABS_TOL_FAST*1e4:.0f} bps tolerance"
    )


@pytest.mark.parametrize("panel,spread,estimator", list(_cells()))
def test_sd_within_relative_tolerance(results, panel, spread, estimator):
    """Published sd matches the paper within SD_REL_TOL_FAST (relative)."""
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
    assert rel <= SD_REL_TOL_FAST, (
        f"Panel {panel}, S={spread:.3f}, {estimator}: "
        f"sd {ours_sd:.3f}% vs paper {paper_sd:.3f}%, "
        f"rel diff {rel:.2%} > {SD_REL_TOL_FAST:.0%} tolerance"
    )
