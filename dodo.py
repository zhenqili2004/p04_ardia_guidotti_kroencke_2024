"""Run or update the project. This file uses the `doit` Python package. It works
like a Makefile, but is Python-based.
"""

import shutil
import sys
from os import environ
from pathlib import Path

sys.path.insert(1, "./src/")

from settings import (  # noqa: E402
    CRSP_CORE_END,
    CRSP_EXTRACT_START,
    TAQ_BENCHMARK_END,
    TAQ_BENCHMARK_START,
    config,
)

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
    raw = DATA_DIR / "crsp_daily" / "raw"
    yield {
        "name": "crsp_daily",
        "doc": "Extract Part B daily OHLC and historical identifiers from WRDS",
        "actions": [[sys.executable, "src/pull_crsp_daily.py", "--source", "legacy"]],
        "targets": [
            raw / "manifest.json",
            raw / "schema_inventory.json",
            raw / "identifier_history.parquet",
        ]
        + [
            raw / f"daily_{y}.parquet"
            for y in range(CRSP_EXTRACT_START.year, CRSP_CORE_END.year + 1)
        ],
        "file_dep": ["src/pull_crsp_daily.py", "src/crsp_schema.py", "src/settings.py"],
        "clean": [],
    }


def task_clean_crsp_daily():
    """Clean Part B CRSP inputs and preserve an observation-level audit."""
    root = DATA_DIR / "crsp_daily"
    years = range(CRSP_EXTRACT_START.year, CRSP_CORE_END.year + 1)
    raw_files = [
        root / "raw" / "manifest.json",
        root / "raw" / "identifier_history.parquet",
    ]
    raw_files += [root / "raw" / f"daily_{y}.parquet" for y in years]
    targets = [
        root / "clean" / name
        for name in [
            "complete.json",
            "identifier_history.parquet",
            "stock_month_coverage.parquet",
            "monthly_size.parquet",
            "last_observed_size.parquet",
        ]
    ]
    targets += [
        root / "clean" / f"{prefix}_{y}.parquet"
        for y in years
        for prefix in ["daily", "audit"]
    ]
    return {
        "actions": [[sys.executable, "src/clean_crsp_daily.py"]],
        "file_dep": raw_files
        + ["src/clean_crsp_daily.py", "src/settings.py", "src/pull_crsp_daily.py"],
        "targets": targets + [OUTPUT_DIR / "crsp_daily" / "filter_counts.csv"],
        "clean": [],
    }


def task_crsp_coverage():
    """Produce the CRSP-only input-coverage table and figure."""
    return {
        "actions": [[sys.executable, "src/report_crsp_coverage.py"]],
        "file_dep": [
            "src/report_io.py",
            "src/report_crsp_coverage.py",
            "src/settings.py",
            DATA_DIR / "crsp_daily" / "clean" / "complete.json",
            DATA_DIR / "crsp_daily" / "clean" / "stock_month_coverage.parquet",
        ],
        "targets": [
            OUTPUT_DIR / "crsp_daily" / name
            for name in ["monthly_coverage.csv", "coverage.pdf", "coverage.html", "coverage_caption.txt"]
        ],
        "clean": True,
    }


def task_crsp_monthly():
    """Estimate CRSP stock-month spreads and convention sensitivities."""
    root = DATA_DIR / "crsp_daily"
    years = range(CRSP_EXTRACT_START.year, CRSP_CORE_END.year + 1)
    return {
        "actions": [[sys.executable, "src/estimate_crsp_monthly.py"]],
        "file_dep": [
            "src/estimate_crsp_monthly.py",
            "src/estimators/monthly_batch.py",
            "src/settings.py",
            "src/clean_crsp_daily.py",
            "src/pull_crsp_daily.py",
            root / "clean/complete.json",
            root / "clean/stock_month_coverage.parquet",
            root / "clean/monthly_size.parquet",
            root / "raw/manifest.json",
        ]
        + [
            root / folder / f"daily_{year}.parquet"
            for folder in ["clean", "raw"]
            for year in years
        ],
        "targets": [root / "monthly/complete.json", root / "monthly/manifest.json"]
        + [root / "monthly" / f"estimates_{year}.parquet" for year in years],
        "clean": [],
        "verbosity": 2,
    }


def task_crsp_monthly_report():
    """Report monthly estimator availability and matched sensitivity comparisons."""
    root = DATA_DIR / "crsp_daily/monthly"
    return {
        "actions": [[sys.executable, "src/report_crsp_monthly.py"]],
        "file_dep": [
            "src/report_io.py",
            "src/report_crsp_monthly.py",
            "src/estimate_crsp_monthly.py",
            "src/settings.py",
            "src/pull_crsp_daily.py",
            root / "complete.json",
            OUTPUT_DIR / "crsp_monthly/validation.json",
        ]
        + [
            root / f"estimates_{year}.parquet"
            for year in range(CRSP_EXTRACT_START.year, CRSP_CORE_END.year + 1)
        ],
        "targets": [
            OUTPUT_DIR / "crsp_monthly" / name
            for name in [
                "summary.json",
                "estimator_coverage.csv",
                "failure_reasons.csv",
                "monthly_coverage.csv",
                "sensitivity_comparison.csv",
                "estimator_coverage.pdf",
                "estimator_coverage.html",
                "caption.txt",
            ]
        ],
        "clean": True,
        "verbosity": 2,
    }


def task_validate_crsp_monthly():
    """Check saved monthly estimates and common-sample flags before reporting."""
    root = DATA_DIR / "crsp_daily/monthly"
    return {
        "actions": [[sys.executable, "src/validate_crsp_monthly.py"]],
        "file_dep": [
            "src/validate_crsp_monthly.py",
            "src/estimate_crsp_monthly.py",
            "src/settings.py",
            "src/pull_crsp_daily.py",
            root / "complete.json",
            DATA_DIR / "crsp_daily/clean/stock_month_coverage.parquet",
        ]
        + [
            root / f"estimates_{y}.parquet"
            for y in range(CRSP_EXTRACT_START.year, CRSP_CORE_END.year + 1)
        ],
        "targets": [OUTPUT_DIR / "crsp_monthly/validation.json"],
        "clean": True,
        "verbosity": 2,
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


def task_table2():
    """Reproduce Ardia-Guidotti-Kroencke (2024) Table 2 with eight estimators.

    Default scale is TRIALS_DEFAULT = 2,000 trials per cell. The resulting ``table2.csv`` is consumed by
    ``test_table2.py`` via ``task_run_pytest``'s ``file_dep``, so the
    numbers published in the report are exactly the numbers the tests
    check. To run the paper's full 10,000 trials, invoke the script
    directly with ``python src/simulations/table2.py --full``.
    """
    return {
        "actions": ["python ./src/simulations/table2.py"],
        "targets": [
            OUTPUT_DIR / "simulations" / "table2.csv",
            OUTPUT_DIR / "simulations" / "table2.tex",
            OUTPUT_DIR / "simulations" / "table2_diffs.csv",
        ],
        "file_dep": [
            "./src/simulations/__init__.py",
            "./src/simulations/table2.py",
            "./src/simulations/paper_values.py",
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


def task_figure3():
    """Reproduce Ardia-Guidotti-Kroencke (2024) Figure 3: sd vs spread, 8 estimators.

    Default scale is TRIALS_DEFAULT = 2,000 trials per spread. To run the paper's exact design (10,000 trials x 16 spreads
    on the same 21-day x 390-minute grid as Table 2 Panel A), invoke the
    script directly with ``python src/simulations/figure3.py --full``.
    Figure 3 uses GMM (Eq. 22 with identity weighting) in place of Roll;
    see the module docstring.
    """
    return {
        "actions": ["python ./src/simulations/figure3.py"],
        "targets": [
            OUTPUT_DIR / "simulations" / "figure3.csv",
            OUTPUT_DIR / "simulations" / "figure3.pdf",
            OUTPUT_DIR / "simulations" / "figure3.html",
        ],
        "file_dep": [
            "src/report_io.py",
            "./src/simulations/__init__.py",
            "./src/simulations/figure3.py",
            "./src/simulations/paper_values.py",
            "./src/simulations/simulator.py",
            "./src/settings.py",
            "./src/estimators/__init__.py",
            "./src/estimators/edge.py",
            "./src/estimators/edge_moments.py",
            "./src/estimators/gmm_identity.py",
            "./src/estimators/corwin_schultz.py",
            "./src/estimators/abdi_ranaldo.py",
        ],
        "clean": True,
        "verbosity": 2,
    }


def task_figure2():
    """Reproduce Ardia-Guidotti-Kroencke (2024) Figure 2: estimated spread vs trading frequency.

    Paper-faithful **single-series** design: for each frequency, one
    estimate per estimator from one whole 210,000-bar series (10,000
    months x 21 days). Default scale is the paper's exact design
    (FIGURE2_BARS_DEFAULT = 210,000 bars). Unit
    tests pass a small ``n_bars`` directly to ``run_figure2`` so they
    stay fast; nothing else is parameterised.

    Estimators plotted: EDGE, AR, CS (the paper's three) plus Roll as an
    explicit extra comparison, labelled as such in the legend. This is a
    separate pipeline from ``monte_carlo.py``; see the module docstring.
    """
    return {
        "actions": ["python ./src/simulations/figure2.py"],
        "targets": [
            OUTPUT_DIR / "simulations" / "figure2.csv",
            OUTPUT_DIR / "simulations" / "figure2.pdf",
            OUTPUT_DIR / "simulations" / "figure2.html",
        ],
        "file_dep": [
            "src/report_io.py",
            "./src/simulations/__init__.py",
            "./src/simulations/figure2.py",
            "./src/simulations/paper_values.py",
            "./src/simulations/simulator.py",
            "./src/settings.py",
            "./src/estimators/__init__.py",
            "./src/estimators/edge.py",
            "./src/estimators/edge_moments.py",
            "./src/estimators/corwin_schultz.py",
            "./src/estimators/abdi_ranaldo.py",
            "./src/estimators/roll.py",
        ],
        "clean": True,
        "verbosity": 2,
    }


# Part A LaTeX macros: every number the simulations report cites in prose, so
# the report compiles with the current table2.csv and figure3.csv rather than
# with hand-typed values that could drift.
SIMULATIONS_DIR = OUTPUT_DIR / "simulations"
SIMULATIONS_MACROS = SIMULATIONS_DIR / "simulations_macros.tex"


def task_simulations_macros():
    """Write the Part A LaTeX macros (`simulations_macros.tex`) from the CSVs."""
    return {
        "actions": ["python ./src/simulations/make_macros.py"],
        "targets": [SIMULATIONS_MACROS],
        "file_dep": [
            SIMULATIONS_DIR / "table2.csv",
            SIMULATIONS_DIR / "figure3.csv",
            SIMULATIONS_DIR / "figure2.csv",
            "./src/simulations/make_macros.py",
            "./src/simulations/paper_values.py",
            "./src/simulations/figure3.py",
            "./src/simulations/figure2.py",
            "./src/settings.py",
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
            "./src/extension/__init__.py",
            "./src/extension/make_exhibits.py",
            "./src/simulations/__init__.py",
            "./src/simulations/paper_values.py",
            "./src/extension/criteria.py",
            "./src/extension/predictions.py",
            "./src/extension/diagnostics.py",
            "./src/extension/experiments.py",
            "./src/extension/verdicts.py",
        ],
        "clean": True,
        "verbosity": 2,
    }


##################################
## Notebooks (jupytext percent format, executed and exported to OUTPUT_DIR)
##################################
environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"


def jupyter_execute_notebook(notebook_path):
    return (
        "jupyter nbconvert --execute --to notebook "
        f"--ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
    )


def jupyter_to_html(notebook_path, output_dir=OUTPUT_DIR):
    return f"jupyter nbconvert --to html --output-dir={output_dir} {notebook_path}"


def move_file(from_path, to_dir):
    """A Python action that moves a file into a folder (no shell `mv`/`move`)."""

    def _move():
        source = Path(from_path)
        target_dir = Path(to_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target_dir / source.name))

    return _move


# One entry per notebook: its jupytext source, what it reads (it reruns when
# these change) and any extra files it writes. Add yours here.
notebook_tasks = {
    "01_simulations_tour.ipynb.py": {
        "path": "./src/01_simulations_tour.ipynb.py",
        "file_dep": [
            SIMULATIONS_DIR / "table2.csv",
            SIMULATIONS_DIR / "figure2.csv",
            SIMULATIONS_DIR / "figure2.pdf",
            SIMULATIONS_DIR / "figure2.html",
            SIMULATIONS_DIR / "figure3.csv",
            SIMULATIONS_DIR / "figure3.pdf",
            SIMULATIONS_DIR / "figure3.html",
            "./src/settings.py",
            "./src/simulations/__init__.py",
            "./src/simulations/figure2.py",
            "./src/simulations/figure3.py",
            "./src/simulations/make_macros.py",
            "./src/simulations/paper_values.py",
            "./src/estimators/__init__.py",
            "./src/estimators/edge.py",
            "./src/estimators/edge_moments.py",
            "./src/estimators/gmm_identity.py",
            "./src/estimators/corwin_schultz.py",
            "./src/estimators/abdi_ranaldo.py",
            "./src/estimators/roll.py",
            "./src/estimators/_fixtures/ohlc.csv",
        ],
        "targets": [],
    },
    # Real data (WRDS): runs after Parts B and C; prints no CRSP/TAQ rows.
    "02_crsp_taq_tour.ipynb.py": {
        "path": "./src/02_crsp_taq_tour.ipynb.py",
        "file_dep": [
            OUTPUT_DIR / "crsp_daily" / "filter_counts.csv",
            OUTPUT_DIR / "crsp_monthly" / "estimator_coverage.csv",
            OUTPUT_DIR / "crsp_monthly" / "failure_reasons.csv",
            DATA_DIR / "crsp_daily" / "monthly" / "complete.json",
            OUTPUT_DIR / "taq" / "match_counts.csv",
            OUTPUT_DIR / "taq" / "validation_table.csv",
            DATA_DIR / "taq" / "benchmark" / "hj_monthly.parquet",
            DATA_DIR / "crsp_taq" / "panel.parquet",
            OUTPUT_DIR / "crsp_taq" / "table3_sample_counts.csv",
            *(OUTPUT_DIR / "crsp_taq" / f"table3_{w}.csv"
              for w in ("paper_window", "extended", "post_paper")),
            OUTPUT_DIR / "crsp_taq" / "fig4_cross_sectional_corr.csv",
            OUTPUT_DIR / "crsp_taq" / "fig5_size_decile_corr_paper_window.csv",
            OUTPUT_DIR / "crsp_taq" / "table4_panel_b_paper_window.csv",
            "./src/settings.py",
        ],
        "targets": [],
    },
    "05_extension_tour.ipynb.py": {
        "path": "./src/05_extension_tour.ipynb.py",
        "file_dep": [
            *EXTENSION_SUMMARIES,
            EXTENSION_DIR / "e1_order_splitting_trials.parquet",
            EXTENSION_VERDICTS,
            "./src/settings.py",
            "./src/extension/__init__.py",
            "./src/extension/criteria.py",
            "./src/extension/diagnostics.py",
            "./src/extension/experiments.py",
            "./src/extension/make_exhibits.py",
            "./src/simulations/__init__.py",
            "./src/simulations/paper_values.py",
            "./src/estimators/_fixtures/ohlc.csv",
        ],
        "targets": [],
    },
}


def task_run_notebooks():
    """Convert, execute and export each notebook in `notebook_tasks`."""
    for notebook, spec in notebook_tasks.items():
        pyfile_path = Path(spec["path"])
        notebook_path = pyfile_path.with_suffix("")  # strips .py, leaves .ipynb
        notebook_name = notebook_path.stem
        yield {
            "name": notebook,
            "actions": [
                f"jupytext --to notebook --output {notebook_path} {pyfile_path}",
                jupyter_execute_notebook(notebook_path),
                jupyter_to_html(notebook_path),
                move_file(notebook_path, OUTPUT_DIR),
            ],
            "file_dep": [pyfile_path, *spec["file_dep"]],
            "targets": [
                OUTPUT_DIR / f"{notebook_name}.html",
                OUTPUT_DIR / f"{notebook_name}.ipynb",
                *spec["targets"],
            ],
            "clean": True,
        }


def task_build_chartbook_site():
    """Build the ChartBook site (published to GitHub Pages)."""
    # Everything chartbook.toml registers, so the site is built after it exists.
    notebook_outputs = [
        OUTPUT_DIR / f"{Path(spec['path']).with_suffix('').stem}.ipynb"
        for spec in notebook_tasks.values()
    ]
    return {
        "actions": ["chartbook docs build -f"],
        "targets": ["./docs/index.html"],
        "file_dep": [
            "./README.md",
            "./chartbook.toml",
            *notebook_outputs,
            SIMULATIONS_DIR / "table2.csv",
            SIMULATIONS_DIR / "figure2.csv",
            SIMULATIONS_DIR / "figure2.pdf",
            SIMULATIONS_DIR / "figure2.html",
            SIMULATIONS_DIR / "figure3.csv",
            SIMULATIONS_DIR / "figure3.pdf",
            SIMULATIONS_DIR / "figure3.html",
            *EXTENSION_SUMMARIES,
            EXTENSION_VERDICTS,
            *(EXTENSION_DIR / f"fig_{name}.html" for name in EXTENSION_FIGURES),
            # Parts B and C (real WRDS data): the site documents these files,
            # so it is built after them (without them, chartbook either stops
            # or shows each as not built). To preview the site without WRDS
            # data, run `chartbook docs build -f --no-strict` instead.
            DATA_DIR / "crsp_daily" / "clean" / "complete.json",
            CRSP_MONTHLY_DIR / "complete.json",
            DATA_DIR / "taq" / "benchmark" / "hj_monthly.parquet",
            DATA_DIR / "crsp_taq" / "panel.parquet",
            *(OUTPUT_DIR / "crsp_taq" / f"table3_{w}.csv"
              for w in ("paper_window", "extended", "post_paper")),
            *(OUTPUT_DIR / "crsp_taq" / f"table3_four_method_{w}.csv"
              for w in ("paper_window", "extended", "post_paper")),
            OUTPUT_DIR / "crsp_taq" / "table3_sample_counts.csv",
            *(OUTPUT_DIR / "crsp_taq" / f"{name}_{window}.csv"
              for window in ("paper_window", "extended", "post_paper")
              for name in (
                  "table4", "table4_diffs", "table4_sample_counts", "table4_cutoffs",
                  *(f"table4_panel_{panel}" for panel in "abcde"),
              )),
            OUTPUT_DIR / "crsp_taq" / "fig4_cross_sectional_corr.csv",
            OUTPUT_DIR / "crsp_taq" / "fig5_size_decile_corr_paper_window.csv",
            OUTPUT_DIR / "crsp_taq" / "fig5_size_decile_corr_extended.csv",
            OUTPUT_DIR / "crsp_taq" / "fig4.pdf",
            OUTPUT_DIR / "crsp_taq" / "fig4.html",
            OUTPUT_DIR / "crsp_taq" / "fig5.pdf",
            OUTPUT_DIR / "crsp_taq" / "fig5.html",
            OUTPUT_DIR / "crsp_taq" / "fig5_extended.pdf",
            OUTPUT_DIR / "crsp_taq" / "fig5_extended.html",
            OUTPUT_DIR / "crsp_daily" / "monthly_coverage.csv",
            OUTPUT_DIR / "crsp_daily" / "coverage.pdf",
            OUTPUT_DIR / "crsp_daily" / "coverage.html",
            OUTPUT_DIR / "crsp_monthly" / "monthly_coverage.csv",
            OUTPUT_DIR / "crsp_monthly" / "estimator_coverage.pdf",
            OUTPUT_DIR / "crsp_monthly" / "estimator_coverage.html",
            OUTPUT_DIR / "taq" / "coverage_by_month.csv",
            OUTPUT_DIR / "taq" / "coverage.pdf",
            OUTPUT_DIR / "taq" / "coverage.html",
            *sorted(Path("./docs_src").rglob("*.md")),
        ],
        "clean": True,
    }


def task_run_pytest():
    """Run pytest and save a JUnit XML report to OUTPUT_DIR.

    ``table2.csv`` is listed as a ``file_dep`` so ``test_table2.py``'s
    fixture always sees an up-to-date CSV when invoked via ``doit``
    (published numbers = tested numbers). CI replicates this by running
    ``python src/simulations/table2.py`` before ``pytest`` in
    ``.github/workflows/tests.yml``.
    """
    src_py_files = list(Path("./src").rglob("*.py"))
    test_output = OUTPUT_DIR / "pytest_results.xml"
    table2_csv = OUTPUT_DIR / "simulations" / "table2.csv"

    def run_pytest():
        import subprocess

        result = subprocess.run(["pytest", f"--junitxml={test_output}"])
        if result.returncode != 0:
            Path(test_output).unlink(missing_ok=True)
            raise RuntimeError(f"pytest failed with exit code {result.returncode}")

    return {
        "actions": [run_pytest],
        "targets": [test_output],
        # table2.csv pins the Table 2 reproduction (test_table2.py); the
        # verdict file and the exhibits pin the extension
        # (test_extension_verdicts.py, test_extension_exhibits.py). All are
        # listed so the tests see up-to-date inputs under `doit run_pytest`
        # and rerun when any of them changes.
        "file_dep": src_py_files + [table2_csv, EXTENSION_VERDICTS, *EXTENSION_EXHIBITS],
        "clean": True,
        "verbosity": 2,
    }


##################################
## Part C: TAQ benchmark and empirical comparison
##################################

TAQ_YEARS = range(TAQ_BENCHMARK_START.year, TAQ_BENCHMARK_END.year + 1)
TAQ_RAW = DATA_DIR / "taq" / "raw"
CRSP_MONTHLY_DIR = DATA_DIR / "crsp_daily" / "monthly"


def task_pull_taq():
    """Pull Daily TAQ spreads (WRDS IID), master CUSIPs and the WRDS link."""
    return {
        "actions": [[sys.executable, "src/pull_taq.py"]],
        "file_dep": ["src/pull_taq.py", "src/pull_crsp_daily.py", "src/settings.py"],
        "targets": [TAQ_RAW / "complete.json"]
        + [
            TAQ_RAW / f"{name}_{year}.parquet"
            for name in ["iid", "master", "link"]
            for year in TAQ_YEARS
        ],
        "clean": [],
        "verbosity": 2,
    }


def task_taq_benchmark():
    """Match TAQ symbols to PERMNOs and build the monthly HJ benchmark."""
    return {
        "actions": [[sys.executable, "src/build_taq_benchmark.py"]],
        "file_dep": [
            "src/build_taq_benchmark.py",
            "src/pull_taq.py",
            "src/clean_crsp_daily.py",
            "src/pull_crsp_daily.py",
            "src/settings.py",
            TAQ_RAW / "complete.json",
            DATA_DIR / "crsp_daily" / "clean" / "identifier_history.parquet",
        ],
        "targets": [
            DATA_DIR / "taq" / "benchmark" / "hj_monthly.parquet",
            DATA_DIR / "taq" / "benchmark" / "complete.json",
            OUTPUT_DIR / "taq" / "match_counts.csv",
            OUTPUT_DIR / "taq" / "link_reconciliation.csv",
        ],
        "clean": True,
        "verbosity": 2,
    }


def task_crsp_taq_panel():
    """Keep TAQ-covered Part B stock-months with all four estimators."""
    return {
        "actions": [[sys.executable, "src/merge_crsp_taq.py"]],
        "file_dep": [
            "src/merge_crsp_taq.py",
            "src/empirical_sample.py",
            "src/clean_crsp_daily.py",
            "src/settings.py",
            DATA_DIR / "taq" / "benchmark" / "hj_monthly.parquet",
            CRSP_MONTHLY_DIR / "complete.json",
        ],
        "targets": [
            DATA_DIR / "crsp_taq" / "panel.parquet",
            OUTPUT_DIR / "crsp_taq" / "sample_counts.csv",
        ],
        "clean": True,
        "verbosity": 2,
    }


def task_taq_validation():
    """TAQ match coverage, WRDS-link reconciliation and HJ sanity checks."""
    return {
        "actions": [[sys.executable, "src/report_taq_validation.py"]],
        "file_dep": [
            "src/report_io.py",
            "src/report_taq_validation.py",
            "src/merge_crsp_taq.py",
            "src/empirical_sample.py",
            "src/pull_crsp_daily.py",
            "src/settings.py",
            DATA_DIR / "taq" / "benchmark" / "hj_monthly.parquet",
            OUTPUT_DIR / "taq" / "match_counts.csv",
            OUTPUT_DIR / "taq" / "link_reconciliation.csv",
            CRSP_MONTHLY_DIR / "complete.json",
        ],
        "targets": [
            OUTPUT_DIR / "taq" / name
            for name in [
                "validation.json",
                "validation_table.csv",
                "coverage_by_month.csv",
                "coverage.pdf",
                "coverage.html",
                "coverage_caption.txt",
            ]
        ],
        "clean": True,
        "verbosity": 2,
    }


def task_crsp_taq_report():
    """Table 3 and Figures 4-5: estimators versus the HJ benchmark."""
    return {
        "actions": [[sys.executable, "src/analyze_crsp_taq.py"]],
        "file_dep": [
            "src/analyze_crsp_taq.py",
            "src/empirical_sample.py",
            "src/empirical_groups.py",
            DATA_DIR / "crsp_daily/clean/monthly_size.parquet",
            "src/report_io.py",
            "src/settings.py",
            "src/simulations/paper_values_empirical.py",
            DATA_DIR / "crsp_taq" / "panel.parquet",
        ],
        "targets": [
            OUTPUT_DIR / "crsp_taq" / name
            for name in [
                *(
                    f"table3_{window}{suffix}"
                    for window in ["paper_window", "extended", "post_paper"]
                    for suffix in [".csv", ".tex", "_caption.txt"]
                ),
                *(
                    f"table3_diffs_{window}.csv"
                    for window in ["paper_window", "extended", "post_paper"]
                ),
                *(
                    f"fig5_size_decile_corr_{window}.csv"
                    for window in ["paper_window", "extended", "post_paper"]
                ),
                "table3_sample_counts.csv",
                *(f"table3_four_method_{w}.csv"
                  for w in ["paper_window", "extended", "post_paper"]),
                "fig4.pdf",
                "fig4.html",
                "fig4_cross_sectional_corr.csv",
                "fig4_caption.txt",
                "fig5.pdf",
                "fig5.html",
                "fig5_caption.txt",
                "fig5_extended.pdf",
                "fig5_extended.html",
                "fig5_extended_caption.txt",
                "summary.json",
            ]
        ],
        "clean": True,
        "verbosity": 2,
    }


def task_table3_update():
    """Build and validate the complete 2022-2024 Table 3 update."""
    report = OUTPUT_DIR / "crsp_taq"
    return {
        "actions": [[sys.executable, "src/validate_table3_update.py"]],
        "file_dep": [
            "src/validate_table3_update.py",
            "src/analyze_crsp_taq.py",
            "src/empirical_sample.py",
            "src/report_io.py",
            "src/settings.py",
            DATA_DIR / "crsp_taq/panel.parquet",
            OUTPUT_DIR / "crsp_monthly/validation.json",
            OUTPUT_DIR / "taq/validation.json",
        ] + [
            report / f"table3_{window}.csv"
            for window in ["paper_window", "extended", "post_paper"]
        ],
        "targets": [report / "update_validation.json", report / "update_caption.txt"],
        "clean": True,
        "verbosity": 2,
    }


def task_table4():
    """Produce all five Table 4 panels for eight estimators and three windows."""
    report = OUTPUT_DIR / "crsp_taq"
    windows = ["paper_window", "extended", "post_paper"]
    return {
        "actions": [[sys.executable, "src/report_table4.py"]],
        "file_dep": [
            "src/report_table4.py", "src/analyze_crsp_taq.py",
            "src/empirical_groups.py",
            "src/empirical_sample.py", "src/report_io.py", "src/settings.py",
            "src/simulations/paper_values_empirical.py",
            DATA_DIR / "crsp_taq/panel.parquet",
            DATA_DIR / "crsp_daily/clean/monthly_size.parquet",
        ],
        "targets": [
            report / f"table4_panel_{panel}_{window}{suffix}"
            for panel in "abcde" for window in windows
            for suffix in [".csv", ".tex", "_caption.txt"]
        ] + [
            report / f"table4_{window}{suffix}"
            for window in windows for suffix in [".csv", ".tex", "_caption.txt"]
        ] + [
            report / f"table4_{kind}_{window}.csv"
            for kind in ["diffs", "cutoffs", "sample_counts"] for window in windows
        ] + [
            DATA_DIR / f"crsp_taq/table4_memberships_{window}.parquet"
            for window in windows
        ] + [report / "table4_validation.json"],
        "clean": True,
        "verbosity": 2,
    }



def task_replication_report():
    """Compile the full report after its generated evidence is available."""
    from build_replication_report import report_inputs

    return {
        "actions": [[sys.executable, "src/build_replication_report.py"]],
        "file_dep": [
            "src/build_replication_report.py", "src/report_empirical.py",
            "src/report_comparisons.py", "src/report_io.py",
            "src/simulations/paper_values.py",
            "src/empirical_sample.py", "src/settings.py", "reports/.latexmkrc",
            *(str(p) for p in sorted(Path("reports").glob("*.tex"))),
            *report_inputs(OUTPUT_DIR),
        ],
        "targets": [OUTPUT_DIR / "report/replication_report.pdf"],
        "clean": True,
        "verbosity": 2,
    }
