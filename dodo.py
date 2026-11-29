"""Run or update the project. This file uses the `doit` Python package. It works
like a Makefile, but is Python-based.
"""

import sys
from pathlib import Path

sys.path.insert(1, "./src/")

from settings import config  # noqa: E402

DOIT_CONFIG = {"backend": "sqlite3", "dep_file": "./.doit-db.sqlite"}

DATA_DIR = config("DATA_DIR")
OUTPUT_DIR = config("OUTPUT_DIR")
OS_TYPE = config("OS_TYPE")


##################################
## PyDoit tasks
##################################


def task_config():
    """Create empty directories for data and output if they don't exist."""
    return {
        "actions": ["python ./src/settings.py"],
        "targets": [DATA_DIR, OUTPUT_DIR],
        "file_dep": ["./src/settings.py"],
        "clean": [],
    }


def task_pull():
    """Pull data from external sources."""
    yield {
        "name": "crsp_stock",
        "doc": "Pull CRSP daily stock data from WRDS",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_CRSP_stock.py",
        ],
        "targets": [DATA_DIR / "CRSP_monthly_stock.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_CRSP_stock.py"],
        "clean": [],
    }


def task_monte_carlo():
    """Run Task A2 Monte Carlo and write figures / tables to _output/."""
    return {
        "actions": ["python ./src/simulations/monte_carlo.py"],
        "targets": [
            OUTPUT_DIR / "simulations" / "mc_bias_rmse.csv",
            OUTPUT_DIR / "simulations" / "mc_bias_rmse.pdf",
            OUTPUT_DIR / "simulations" / "mc_distribution.pdf",
            OUTPUT_DIR / "simulations" / "mc_summary_table.tex",
        ],
        "file_dep": [
            "./src/simulations/__init__.py",
            "./src/simulations/monte_carlo.py",
            "./src/simulations/simulator.py",
            "./src/settings.py",
            "./src/estimators/__init__.py",
            "./src/estimators/edge.py",
            "./src/estimators/edge_moments.py",
            "./src/estimators/roll.py",
            "./src/estimators/corwin_schultz.py",
            "./src/estimators/abdi_ranaldo.py",
        ],
        "clean": True,
        "verbosity": 2,
    }


# Extension (README "Extension"): one subtask per experiment, each with its
# own outputs. Keys and file stems match `EXPERIMENTS` in
# src/extension/experiments.py.
EXTENSION_DIR = OUTPUT_DIR / "extension"
EXTENSION_EXPERIMENTS = {
    "e1": "e1_order_splitting",
    "e1b": "e1b_prob_thinning",
    "e6": "e6_precision",
    "e1p": "e1p_paper_design",
}
# Scored against criteria.py; e1p (the paper's design) is descriptive only.
EXTENSION_SCORED = ["e1", "e1b", "e6"]
EXTENSION_VERDICTS = EXTENSION_DIR / "criteria_verdicts.parquet"


def task_extension_experiments():
    """Run the extension's Monte Carlo experiments (simulated data only)."""
    file_dep = [
        "./src/settings.py",
        "./src/extension/__init__.py",
        "./src/extension/criteria.py",
        "./src/extension/diagnostics.py",
        "./src/extension/experiments.py",
        "./src/extension/predictions.py",
        "./src/simulations/__init__.py",
        "./src/simulations/simulator.py",
        "./src/simulations/violations.py",
        "./src/estimators/__init__.py",
        "./src/estimators/edge.py",
        "./src/estimators/edge_moments.py",
        "./src/estimators/roll.py",
        "./src/estimators/corwin_schultz.py",
        "./src/estimators/abdi_ranaldo.py",
    ]
    for name, stem in EXTENSION_EXPERIMENTS.items():
        yield {
            "name": name,
            "actions": [f"python ./src/extension/experiments.py {name}"],
            "targets": [
                EXTENSION_DIR / f"{stem}.parquet",
                EXTENSION_DIR / f"{stem}_trials.parquet",
            ],
            "file_dep": file_dep,
            "clean": True,
            "verbosity": 2,
        }


def task_extension_verdicts():
    """Score the extension's results against src/extension/criteria.py."""
    return {
        "actions": ["python ./src/extension/verdicts.py"],
        "targets": [EXTENSION_VERDICTS],
        "file_dep": [
            *(
                EXTENSION_DIR / f"{EXTENSION_EXPERIMENTS[name]}.parquet"
                for name in EXTENSION_SCORED
            ),
            "./src/extension/verdicts.py",
            "./src/extension/criteria.py",
            "./src/extension/experiments.py",
            "./src/estimators/edge.py",
            "./src/estimators/edge_moments.py",
            "./src/estimators/_fixtures/ohlc.csv",
            "./src/estimators/_fixtures/ohlc-miss.csv",
        ],
        "clean": True,
        "verbosity": 2,
    }


# Figures, tables and number macros for reports/extension.tex and the
# ChartBook site. Names match FIGURES / TABLES in src/extension/make_exhibits.py
# (src/tests/test_extension_exhibits.py checks that they agree).
EXTENSION_FIGURES = [
    "splitting_bias",
    "rho_hat_vs_truth",
    "reliability_trades",
    "reliability_precision",
    "prob_thinning",
]
EXTENSION_TABLES = ["splitting", "rho_hat", "verdicts", "paper_design"]
EXTENSION_EXHIBITS = (
    [
        EXTENSION_DIR / f"fig_{name}.{ext}"
        for name in EXTENSION_FIGURES
        for ext in ("pdf", "html")
    ]
    + [EXTENSION_DIR / f"tab_{name}.tex" for name in EXTENSION_TABLES]
    + [EXTENSION_DIR / "extension_macros.tex"]
)
EXTENSION_SUMMARIES = [
    EXTENSION_DIR / f"{stem}.parquet" for stem in EXTENSION_EXPERIMENTS.values()
]


def task_extension_exhibits():
    """Draw the extension's figures, tables and report macros from its results."""
    return {
        "actions": ["python ./src/extension/make_exhibits.py"],
        "targets": EXTENSION_EXHIBITS,
        "file_dep": [
            *EXTENSION_SUMMARIES,
            EXTENSION_DIR / "e1_order_splitting_trials.parquet",
            EXTENSION_VERDICTS,
            "./src/settings.py",
            "./src/extension/make_exhibits.py",
            "./src/extension/paper_values.py",
            "./src/extension/criteria.py",
            "./src/extension/predictions.py",
            "./src/extension/diagnostics.py",
            "./src/extension/experiments.py",
            "./src/extension/verdicts.py",
        ],
        "clean": True,
        "verbosity": 2,
    }


def task_build_chartbook_site():
    """Build the ChartBook site (published to GitHub Pages)."""
    return {
        "actions": ["chartbook docs build -f"],
        "targets": ["./docs/index.html"],
        "file_dep": [
            "./README.md",
            "./chartbook.toml",
        ],
        "clean": True,
    }


def task_run_pytest():
    """Run pytest and save a JUnit XML report to OUTPUT_DIR."""
    src_py_files = list(Path("./src").rglob("*.py"))
    test_output = OUTPUT_DIR / "pytest_results.xml"

    def run_pytest():
        import subprocess

        result = subprocess.run(["pytest", f"--junitxml={test_output}"])
        if result.returncode != 0:
            Path(test_output).unlink(missing_ok=True)
            raise RuntimeError(f"pytest failed with exit code {result.returncode}")

    return {
        "actions": [run_pytest],
        "targets": [test_output],
        # The verdict file and the exhibits make the tests run after the
        # extension's pipeline, and rerun when its results change; the tests
        # check those files (src/tests/test_extension_verdicts.py,
        # src/tests/test_extension_exhibits.py).
        "file_dep": src_py_files + [EXTENSION_VERDICTS, *EXTENSION_EXHIBITS],
        "clean": True,
        "verbosity": 2,
    }
