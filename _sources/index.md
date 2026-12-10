# Efficient Estimation of Bid-Ask Spreads from Open, High, Low, and Close Prices


```{raw} html
<p class="cb-freshness">Code updated <time class="cb-relative-time" datetime="2026-12-10T04:30:28+00:00" title="2026-12-10 04:30 UTC">2026-12-10</time></p>
```


Last updated: {sub-ref}`today`




## Table of Contents

```{toctree}
:maxdepth: 1
:caption: Notebooks 📖
01. Simulations tour: Table 2, Figure 2, and Figure 3 <cb/notebooks/P04/01_simulations_tour>
02. Tour of the cleaned CRSP and TAQ data <cb/notebooks/P04/02_crsp_taq_tour>
05. Extension tour: EDGE when its assumptions fail <cb/notebooks/P04/05_extension_tour>
```



```{toctree}
:maxdepth: 1
:caption: Pipeline Charts 📈
cb/charts.md
```

```{postlist}
:format: "{title}"
```


```{toctree}
:maxdepth: 1
:caption: Pipeline Dataframes 📊
cb/dataframes/P04/a_figure2.md
cb/dataframes/P04/a_figure3.md
cb/dataframes/P04/a_table2.md
cb/dataframes/P04/b_crsp_coverage.md
cb/dataframes/P04/b_estimator_availability.md
cb/dataframes/P04/c_figure4.md
cb/dataframes/P04/c_figure5_full.md
cb/dataframes/P04/c_figure5_paper.md
cb/dataframes/P04/c_table3_full.md
cb/dataframes/P04/c_table3_paper.md
cb/dataframes/P04/c_table3_sample_counts.md
cb/dataframes/P04/c_table3_update.md
cb/dataframes/P04/c_table4_full.md
cb/dataframes/P04/c_table4_paper.md
cb/dataframes/P04/c_table4_update.md
cb/dataframes/P04/c_taq_coverage.md
cb/dataframes/P04/x_criteria_verdicts.md
cb/dataframes/P04/x_order_splitting.md
cb/dataframes/P04/x_paper_design.md
cb/dataframes/P04/x_prob_thinning.md
cb/dataframes/P04/x_rho_hat_precision.md
```









## Pipeline Specs
| Pipeline Name                   | Efficient Estimation of Bid-Ask Spreads from Open, High, Low, and Close Prices                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [P04](./index.md)              |
| Maintainer                      | Zhenqi Li               |
| Contributors                    | Zhenqi Li, Jimmy Zhang, Weijie Shen, Brendon Wang |
| Repository                     | https://github.com/zhenqili2004/p04_ardia_guidotti_kroencke_2024                  |
| Pipeline Web Page               | <a href="https://zhenqili2004.github.io/p04_ardia_guidotti_kroencke_2024/">Pipeline Web Page</a> |
| Date of Last Code Update        | 2026-12-10 04:30:28 UTC           |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [P04:a_figure2](cb/dataframes/P04/a_figure2.md)<br>  [P04:a_figure3](cb/dataframes/P04/a_figure3.md)<br>  [P04:a_table2](cb/dataframes/P04/a_table2.md)<br>  [P04:b_crsp_coverage](cb/dataframes/P04/b_crsp_coverage.md)<br>  [P04:b_estimator_availability](cb/dataframes/P04/b_estimator_availability.md)<br>  [P04:c_figure4](cb/dataframes/P04/c_figure4.md)<br>  [P04:c_figure5_full](cb/dataframes/P04/c_figure5_full.md)<br>  [P04:c_figure5_paper](cb/dataframes/P04/c_figure5_paper.md)<br>  [P04:c_table3_full](cb/dataframes/P04/c_table3_full.md)<br>  [P04:c_table3_paper](cb/dataframes/P04/c_table3_paper.md)<br>  [P04:c_table3_sample_counts](cb/dataframes/P04/c_table3_sample_counts.md)<br>  [P04:c_table3_update](cb/dataframes/P04/c_table3_update.md)<br>  [P04:c_table4_full](cb/dataframes/P04/c_table4_full.md)<br>  [P04:c_table4_paper](cb/dataframes/P04/c_table4_paper.md)<br>  [P04:c_table4_update](cb/dataframes/P04/c_table4_update.md)<br>  [P04:c_taq_coverage](cb/dataframes/P04/c_taq_coverage.md)<br>  [P04:x_criteria_verdicts](cb/dataframes/P04/x_criteria_verdicts.md)<br>  [P04:x_order_splitting](cb/dataframes/P04/x_order_splitting.md)<br>  [P04:x_paper_design](cb/dataframes/P04/x_paper_design.md)<br>  [P04:x_prob_thinning](cb/dataframes/P04/x_prob_thinning.md)<br>  [P04:x_rho_hat_precision](cb/dataframes/P04/x_rho_hat_precision.md)<br>  |


**Build Commands:**
```
doit
```



> **Reference implementation (oracle for our tests):** https://github.com/eguidotti/bidask

## Who would clone this project

Three audiences, each with a concrete reason to run the code rather than read a
PDF:

- **Researchers who use EDGE as a liquidity or trading-cost proxy without TAQ.**
  The replication reproduces Ardia, Guidotti and Kroencke (2024, JFE)'s
  simulation and empirical exhibits end-to-end, extended through December 2024,
  so you can see on current data whether the paper's ranking of EDGE against
  Roll, Corwin–Schultz, Abdi–Ranaldo and the four DGE building blocks still
  holds in your sample window. Every number in the report and on the site comes
  from the committed code; nothing is typed by hand.
- **Microstructure researchers who care about order-flow autocorrelation.**
  The extension (`src/extension/`) derives `rho_hat`, an OHLC-only estimator of
  trade-sign autocorrelation, with pre-registered reliability bounds and a
  rho-robust spread. It is tested in simulation under autocorrelated order
  flow (order splitting), thinning when minutes without trades grow, the
  paper's own simulation design, and a precision map over sample size and
  spread/volatility. The simulator also supports opening/closing auctions,
  a tick grid and permanent price impact; those regimes are documented as
  Priority 2 in [Extension](#extension) and have not been run yet.
  Historical intraday bar data that lacks signed trades (older markets,
  non-US venues) is the natural use case.
- **Instructors and students looking at a worked reproducible-pipeline
  project.** Everything grades against the UChicago FinM Data Pipeline final
  project rubric (see [`PROJECT_SPEC.md`](PROJECT_SPEC.md)): one-command
  run from a clean clone, every statistic auto-generated, CI on every push,
  a registered ChartBook site, and tests that keep each prose claim honest.

The quickest tour is the **live ChartBook site**:
**https://zhenqili2004.github.io/p04_ardia_guidotti_kroencke_2024/** —
no install, no WRDS; every table, chart and tour notebook from the full
pipeline is already rendered. The site is a snapshot rebuilt manually
from `main` when Parts A–C outputs change, not auto-deployed.

If you want to reproduce the numbers, the [`Quick Start`](#quick-start)
below walks a clean clone to the compiled report. To browse the site
locally without WRDS access, see
[Preview the site without WRDS](#preview-the-site-without-wrds).

## About this project

Replication of **Ardia, Guidotti, Kroencke (2024, JFE): *Efficient Estimation of
Bid-Ask Spreads from Open, High, Low, and Close Prices***. UChicago FinM Data
Pipeline final project.

See [`PROJECT_SPEC.md`](PROJECT_SPEC.md) for the full course rubric and
cookiecutter/ChartBook requirements.

## Paper and course brief

You can measure the effective spread directly if you have the trades and quotes.
Most of the time you do not — you have daily open, high, low, and close, and
that is all. The estimators that recover spreads from those four numbers (Roll,
Corwin–Schultz, Abdi–Ranaldo) are biased downward when trading is infrequent,
which is exactly the case where you most want them. This paper derives
estimators that account for discretely observed prices and combines them
optimally "to minimize estimation variance," producing the **EDGE** estimator
now shipping in the [`bidask`](https://github.com/eguidotti/bidask) package.

What makes this a good course project is the validation structure. The
estimator has a published reference implementation, and the quantity it
estimates has an observable ground truth in TAQ. You are not comparing your
output to a printed table — you are comparing it to the thing itself.

### Tasks

1. **Build the price and benchmark panel.** CRSP daily open/high/low/close for
   the sample, plus TAQ effective spreads for the same stock-months as ground
   truth, with a summary table and a coverage figure (this is the data-cleaning
   deliverable).
2. **Replicate the Monte Carlo.** Bias and RMSE of EDGE against Roll,
   Corwin–Schultz, and Abdi–Ranaldo as trading frequency falls.
3. **Replicate the empirical comparison.** Each estimator's correlation
   with TAQ effective spreads (Table 3), Pearson correlations by
   exchange, sub-period and quintile along size, spread and trading
   frequency (Table 4 Panels A–E), and the companion time-series /
   decile figures (Figures 4–5).
4. **Implement the estimator from the paper's equations**, then test your
   implementation against the `bidask` package output — the package is the
   oracle, your code is what is being tested.
5. **Extension: EDGE when its assumptions fail.** Stress-test EDGE and
   its competitors in simulation under autocorrelated trade signs
   (order splitting), thinning by minutes without trades, and the
   paper's own simulation design, and estimate order-flow
   autocorrelation from OHLC prices alone. Opening/closing auctions, a
   tick grid and permanent price impact are Priority 2 and have not been
   run yet. See [Extension](#extension) below.

### Data sources

- **CRSP daily stock file** (WRDS, `crsp`) — daily OHLC inputs for EDGE,
  read via the legacy schema (`dsf` with `dsenames` / `stocknames`;
  `src/pull_crsp_daily.py --source legacy`). The monthly file is not
  pulled.
- **WRDS Intraday Indicators** (WRDS, `taqmsec.wrds_iid_YYYY`) — the
  precomputed Holden–Jacobsen daily effective spreads the paper uses as
  its ground-truth benchmark. October 2003 onwards in our subscription.
- **Daily TAQ master** (WRDS, `taqmsec.mastm_YYYY`) — symbol-to-CUSIP
  mapping used to match TAQ symbols back to CRSP.
- **WRDS CRSP–TAQ link** (WRDS, `wrdsapps_link_crsp_taqm.taqmclink`) —
  used only to reconcile our own match; not consulted when forming it.
- **Extension** — simulated prices only; no external data.
- **Reference implementation**: https://github.com/eguidotti/bidask.

The pipeline does **not** pull raw TAQ trades or NBBO quotes.

### Notes

- *Do not call the package and stop.* The deliverable is your own
  implementation plus the test suite that proves it matches.

### Citation

> Ardia, David, Emanuele Guidotti, and Tim A. Kroencke. "Efficient estimation
> of bid–ask spreads from open, high, low, and close prices." *Journal of
> Financial Economics* 161 (2024): 103916.
> https://doi.org/10.1016/j.jfineco.2024.103916
> (working paper: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3892335)

---

## Quick Start

A linear path from a clean clone to the compiled report and the ChartBook site.
Every step reruns only when its inputs change, so repeating the sequence after
you edit a file reproduces only what you changed.

### 1. Clone the repository

```bash
git clone https://github.com/zhenqili2004/p04_ardia_guidotti_kroencke_2024.git
cd p04_ardia_guidotti_kroencke_2024
```

### 2. Install TexLive (needed to compile the report PDF)

Download and install from [tug.org](https://tug.org/):
[Windows](https://tug.org/texlive/windows.html#install) · [macOS](https://tug.org/mactex/mactex-download.html).
Make sure `latexmk` is on your `PATH` (`latexmk --version` should succeed).

If an existing TinyTeX installation reports a stale `pdflatex` format, rebuild
it with `fmtutil-sys --byfmt pdflatex`. For a user-owned TinyTeX installation
this needs no `sudo`. If `fmtutil-user` reports "path setup is -sys type",
use `fmtutil-sys` instead. See the [validated setup notes](reports/CLEAN_CLONE_VALIDATION.md#setup-checks).

### 3. Install the Python environment

Python 3.14.10 and every package are pinned to exact versions in `uv.lock`, so
everyone who follows either route gets the same versions:

**Route A — uv (recommended).** Install
[uv](https://docs.astral.sh/uv/getting-started/installation/) (for example
`pip install uv`), then from the repository root:

```bash
uv sync --locked   # installs Python 3.14.10 and exactly the uv.lock versions into .venv/
```

Every command below either prefixes `uv run` (for example `uv run doit`) or
runs inside an activated venv (`source .venv/bin/activate`; on Windows
`.venv\Scripts\activate`).

**Route B — conda + pip.** With `conda` (or `mamba` via
[miniforge](https://github.com/conda-forge/miniforge)):

```bash
conda env create -f environment.yml   # Python 3.14.10, then pip install -r requirements.txt
conda activate p04_ardia_guidotti_kroencke_2024
```

`requirements.txt` is exported from `uv.lock`, so pip installs the same versions.
CI fails if the two drift apart, so you can trust either route.

### 4. Configure WRDS credentials

The pipeline reads from WRDS directly via `psycopg2` and will not prompt, so
you need:

- A WRDS account with access to three libraries: **CRSP** (`crsp`; we read
  the daily stock file via the legacy schema), **Daily TAQ** (`taqmsec`;
  we read the WRDS Intraday Indicators and the TAQ master, not raw trades
  or quotes), and the **WRDS CRSP–TAQ link** (`wrdsapps_link_crsp_taqm`;
  used to reconcile our own match). WRDS splits these into separate
  subscriptions; check with your library that your institution has all
  three.
- Credentials in two places:

  **`.env` (username for the project):**
  ```bash
  cp .env.example .env     # on Windows: copy .env.example .env
  # then edit .env and set WRDS_USERNAME=<your WRDS username>
  ```

  **`~/.pgpass` (password for `psycopg2`):** the `wrds` Python package has a
  bootstrap that writes it in the right location
  (Unix/macOS `~/.pgpass`, Windows `%APPDATA%\postgresql\pgpass.conf`). The
  project itself does not use the `wrds` package (it needs pandas < 2.3, no
  Python 3.14 build), so run the bootstrap in a throwaway environment:

  ```bash
  uv run --no-project --python 3.13 --with wrds python -c "import wrds; wrds.Connection()"
  # username: <your WRDS username, same as .env>
  # password: <your WRDS password>
  # "Create .pgpass file now?" -> y
  ```

  Without uv, create the file by hand: one line,
  `wrds-pgdata.wharton.upenn.edu:9737:wrds:<username>:<password>`, saved to
  `~/.pgpass` with `chmod 600 ~/.pgpass` (Unix/macOS) or to
  `%APPDATA%\postgresql\pgpass.conf` (Windows). The bootstrap writes the file
  in plain text with `chmod 600`; it is safe to re-run.

If `doit pull` later fails with a libpq *"no password supplied"* error, the
`.pgpass` file is missing, in the wrong location or has the wrong permissions.

### 5. Run the full pipeline

Check CRSP access first. Granting ChartBook render trust is recommended:

```bash
uv run --locked python src/pull_crsp_daily.py --check
uv run --locked chartbook trust --render  # recommended; see below
uv run --locked doit
```

With Route B's activated conda environment, omit `uv run --locked` from these
commands. ChartBook trust applies to this checkout. In chartbook 0.6.0, the
noninteractive site build inside `doit` can render files within an untrusted
clone without prompting. Render trust avoids the interactive prompt when
building the site directly and permits reading data/output paths outside the
clone; grant it in each new checkout when using those external paths.
The access check covers CRSP; the full run also requires the TAQ and link-table
permissions listed above.

WRDS occasionally cancels a long query or drops the connection (for example
`canceling statement due to conflict with recovery` or `SSL connection has been
closed unexpectedly`). The pull scripts then pull that file again on a new
connection, up to three tries per file. If a pull still stops, run
`uv run --locked doit` again: downloaded files are kept, and the pull resumes
from the first missing one.

`doit` schedules the CRSP pulls, cleaning and monthly estimates; TAQ pulls,
HJ benchmark and CRSP–TAQ merge; Part A simulations and extension; Part C
empirical analyses; notebooks, tests, the ChartBook site and report PDF
according to their dependencies. After a successful run, repeat
`uv run --locked doit` without editing or pulling: every task should show `--`
(skipped), with no `.  ` execution lines.

**Measured clean-clone run:** commit `a588753` completed in **44 min 5 sec**
on an Apple silicon Mac (macOS 15.7.4, arm64), including WRDS downloads,
with **703 tests passed and 3 expected failures**.
The unchanged second run skipped **all 30 tasks** in **0.49 seconds**. The clone
occupied **6.65 GiB**, including **5.73 GiB** of data and **0.88 GiB** for its
Python environment. Allow **10–12 GiB of additional free space** for a new
clone and working headroom; runtime depends on the machine and WRDS service.
These measurements exclude environment installation and external package/TeX
caches. They cover the recorded commit, before the notebook and site URL
changes in PRs #41–42. Current `main` also executes the Part B/C tour notebook
added after this validation; allow additional time for it, which has not been
measured in this clean-clone record. See the [validation record and repeat procedure](reports/CLEAN_CLONE_VALIDATION.md)
for evidence, timing scope and the unresolved ROLL comparisons.

### 6. Where the results live

- **The report PDF:** `_output/report/replication_report.pdf` — the
  single LaTeX document (source: `reports/replication_report.tex`,
  task `replication_report`) containing every table and figure the
  pipeline produces, with captions that state what each exhibit shows.
- **The ChartBook site:** `docs/index.html` — opens locally; every
  registered dataframe and chart links back to the script that writes
  it. The same site is published at
  https://zhenqili2004.github.io/p04_ardia_guidotti_kroencke_2024/
  (snapshot rebuilt manually from `main` when outputs change; not
  auto-deployed).
- **Underlying CSVs, TEX tables and PDFs:** `_output/simulations/`,
  `_output/crsp_taq/`, `_output/crsp_daily/`, `_output/crsp_monthly/`,
  `_output/extension/` — the raw artifacts that feed the PDF and the site.
- **Rendered notebooks:** `_output/01_simulations_tour.ipynb`,
  `_output/02_crsp_taq_tour.ipynb` and `_output/05_extension_tour.ipynb` —
  executed tours of the Part A simulation exhibits, the cleaned CRSP/TAQ data
  and its results (aggregates only), and the extension. Each also has an
  `.html` copy in `_output/`.

### Preview the site without WRDS

If you just want to *browse* the site, use the live version at
https://zhenqili2004.github.io/p04_ardia_guidotti_kroencke_2024/ —
it has the full WRDS-backed build already rendered. The instructions
below are only for when you want to build the site locally from a
clone, without a WRDS subscription.

Without WRDS access you can still see the site's structure and the
WRDS-free results, in two separate steps.

**The site.** On a fresh clone, before running `doit`, render it in lax mode:

```bash
chartbook docs build -f --no-strict
```

Open `docs/index.html`: every page, write-up and data description is there,
with each table, chart and notebook marked "not built". Run this *before*
building anything. With chartbook 0.6.0, `--no-strict` renders placeholders
only while a project has built nothing; once some registered outputs exist
(Part A) but the WRDS-fed ones do not, the build stops and lists the missing
files instead.

**The WRDS-free results.** Part A, the extension and their two tour notebooks
need no WRDS data:

```bash
doit table2 figure2 figure3 simulations_macros \
     extension_experiments extension_verdicts extension_exhibits \
     run_notebooks:01_simulations_tour.ipynb.py \
     run_notebooks:05_extension_tour.ipynb.py
```

The tables, figures and executed notebooks are then in `_output/simulations/`,
`_output/extension/` and `_output/0{1,5}_*.html`. Name the two notebook
subtasks: a bare `run_notebooks` also runs `02_crsp_taq_tour`, which reads the
WRDS-built panel and cannot run without it. The full site, with every page
filled in, needs the complete `doit` run.

---

## Extension

*Agreed with Prof. Bejarano by email on 2026-11-20.*

**Question.** EDGE is derived, and evaluated in the paper's Monte Carlo, only under the paper's
Assumptions 1-3 (fundamental returns that are not serially correlated, and bid-ask bounces that are
serially uncorrelated, mean zero, and uncorrelated with fundamental returns). We ask how EDGE behaves when those
assumptions fail, and we show that EDGE's two moment conditions identify order-flow (trade-sign)
autocorrelation from OHLC prices alone. Earlier work on autocorrelated order flow
(Choi, Salandro & Shastri, 1988) needs trade-level data to estimate it.

**Who would use it.**
- Researchers who use EDGE as a trading-cost or liquidity proxy without TAQ. They learn when order
  splitting biases EDGE, and can switch to the rho-robust spread estimate or flag those observations.
- Microstructure researchers who study order-flow persistence where only bars exist (historical
  intraday bars, markets without signed trades). They get an estimate of order-flow autocorrelation,
  with a standard error, without trade-level data. The estimator targets intraday bars during
  continuous trading, not U.S. daily bars, which open and close with auctions.

**Priority 1 (the core deliverable, per instructor guidance)**
1. A simulator that extends the paper's Monte Carlo with autocorrelated trade signs (order splitting, `rho`,
   with persistence passed from trade to trade or decaying with time) and variable trading frequency. The main
   results vary the number of trades per bar; thinning by minutes without trades is reported separately.
2. Bias, RMSE and fraction of non-positive estimates of EDGE, its four DGE building blocks, AR, CS and Roll
   as `rho` and trading frequency vary. Estimates follow the paper's conventions: CS includes the overnight
   adjustment, and a negative squared-spread estimate is reset to zero only at the final estimate (Eq. 26),
   not window by window, as in its simulations (Table 2, which reports means and standard deviations). The
   fraction of non-positive estimates, which the paper reports for its empirical estimates (Table 3), is
   counted before that reset.
3. An OHLC-only estimator of order-flow autocorrelation, `rho_hat = 1 - mean(x2) / mean(x1)`, where x1 and x2 are
   EDGE's two moment conditions, with a delta-method Newey-West standard error, and a rho-robust spread
   estimate `sqrt(max(mean(x1), 0))`. Exposed as tested, documented functions:
   `edge_moments`, `rho_hat`, `spread_x1`, `edge_diagnostics`.
4. A reliability map showing where EDGE and `rho_hat` can be trusted: trades per bar, sample size,
   and spread relative to volatility.

**Priority 2 (secondary; delivered if time permits, per instructor guidance)**
5. The same stress test, and the matching parts of the reliability map, under opening/closing auctions,
   a tick grid, and permanent price impact (informed trading), including order splitting and price impact
   together.

**How we will know it worked** (thresholds committed in `src/extension/criteria.py` before the final runs)
- Our EDGE matches the `bidask` package to 1e-10.
- With no violations, the simulator reproduces the paper's Table 2 (shared with the replication task).
- Order splitting: EDGE's bias matches the derived E[S_hat^2] = (1 - w2 * rho_b) * S^2, where w2 is EDGE's
  weight on x2 and rho_b is the sign correlation of the two adjacent trades at a bar boundary (the previous
  close and the next open): rho_b = rho when sign persistence passes from trade to trade, and it is smaller
  when persistence decays with time and those two trades are far apart.
- In the applicable region (>= 20 trades per bar, >= 2,000 bars, spread/volatility >= 0.67, no auctions,
  no ticks, no price impact): |median bias of rho_hat| <= 0.05, and 95% interval coverage between 90% and 98%.
- Priority 2 predictions: (1 - alpha) * S^2 under price impact; S / sqrt(2) when the open is an auction.
- Spread estimates are compared with two truths: the effective spread of all trades, and that of the open
  and close trades, sqrt((S_o^2 + S_c^2) / 2), whose square is what EDGE targets.
- Failure regions (thin trading, auctions, ticks, rho and impact together) are reported as results.

*Note on tolerances.* We explored a prototype before writing these thresholds. They were fixed after that
exploration and before the final runs, which use new code and new seeds.

**Stretch (not committed)**
- Analytical results for order splitting and price impact together (MRR-type model).
- A finite-trades correction for `rho_hat`.

**How to run.** The extension uses simulated prices only, so it needs no WRDS account and no `.env`:

```bash
doit extension_experiments extension_verdicts extension_exhibits run_notebooks
```

This runs the Priority 1 experiments at the default scale (400 trials per cell;
it uses up to 8 worker processes), scores them against
`src/extension/criteria.py`, draws the figures, tables and report macros, and executes the extension's
notebook. Each step reruns only when its inputs change.
Seeds are committed constants, so every run of the same commit gives the same numbers, whatever
the number of processes. The numbers in the report come from this default run.
`python src/extension/experiments.py e1 --full` (1,000 trials per cell) is only a check that the
conclusions do not change.

*Design note.* The replication's Monte Carlo (Task A2) uses spread 1% and a per-bar volatility of 3%
(spread/volatility 0.33). `e1` keeps the spread at 1% and lowers the per-bar volatility to 1%/0.67 = 1.49%,
so spread/volatility = 0.67, because at 0.33 `rho_hat` is too noisy with 2,000 bars (sd about 0.27) and the
pre-registered applicable region requires spread/volatility >= 0.67. That bound was committed in `1415da9` (PR #1),
before the experiment code existed, and `e1`'s ratio is in the first commit of `experiments.py`, `e5e3b1f`, unchanged
since. `e6` and `e1p` cover spread/volatility 0.33.

**Outputs.** In `_output/extension/`:
- `e1_order_splitting.parquet`: order splitting, `rho` x trades per bar (every minute trades);
- `e1b_prob_thinning.parquet`: thinning by minutes without trades, under both sign-persistence models;
- `e6_precision.parquet`: precision of `rho_hat` by sample size and spread/volatility;
- `e1p_paper_design.parquet`: the paper's simulation design (one month of 21 daily bars, daily volatility 3%,
  spread 1% and 3%) with the same `rho` x trades grid, descriptive only. With `rho = 0` and 390 trades a day it is
  a consistency check with the paper's Table 2, Panel A (S = 1%: EDGE 0.90%, CS 1.03%), not a replication of it,
  which is the replication task's. It also shows that one month of daily bars cannot estimate `rho`;
- each with a `*_trials.parquet` holding every trial;
- `criteria_verdicts.parquet`: one row per pre-registered criterion and cell it applies to (in `e1`, `e1b`
  and `e6`; `e1p` gets none), with the statistic, its bounds and whether it passed. A criterion that is not met is reported, not hidden.
  The price-impact and opening-auction predictions (Priority 2) apply to no cell of these experiments, so they have no rows yet;
- `fig_*.pdf` (for the report) and `fig_*.html` (for the ChartBook site): EDGE and its building blocks
  against `rho` with the predicted bias, `rho_hat` against the true boundary correlation, the reliability
  maps (trades per bar x `rho`; sample size x spread/volatility) and thinning by minutes without trades;
- `tab_*.tex`: the tables of the report section, and `extension_macros.tex`, every number its text cites.

The report section is `reports/extension.tex` (a section without a preamble, for the main report to
`\input`), and the notebook `src/05_extension_tour.ipynb.py` walks through the results
(executed to `_output/05_extension_tour.html`). The figures, tables and macros come from
`src/extension/make_exhibits.py`, which only reads the result files above, so no number in the report is
typed by hand. `chartbook.toml` registers the summaries, the verdicts, the figures and the notebook.

---

## Task-specific commands

The main [`Quick Start`](#quick-start) runs the whole pipeline. If you only
need one piece:

- **Part B CRSP panel.** See [CRSP_DATA.md](CRSP_DATA.md) for sample, cleaning,
  historical identifiers, monthly estimation decisions, column meanings,
  coverage and reproduction commands. [CRSP_MONTHLY.md](CRSP_MONTHLY.md) records
  implementation and optional R validation. Run `doit crsp_coverage` for the
  daily inputs and `doit crsp_monthly_report` for the monthly estimates.
- **Part C TAQ benchmark** (HJ effective spreads, the CRSP–TAQ panel,
  Table 3 and Figures 4–5). See [TAQ_BENCHMARK.md](TAQ_BENCHMARK.md).
  After Part B's monthly estimates exist, run
  `doit crsp_taq_report taq_validation`. Table 4 has its own task; see
  the bullet below.
- **Table 3 update through December 2024.** See [TABLE3_UPDATE.md](TABLE3_UPDATE.md).
  After credential setup (above), run `doit table3_update`. This builds the CRSP
  and TAQ inputs, validates them, and produces separate paper-period,
  extended-period and 2022–2024 tables plus a generated conclusion. The task
  fails if any of the 36 update months is missing or the saved tables are stale.
  If you already have the 2021 CRSP cache, use the separate-directory commands
  in `TABLE3_UPDATE.md`; its immutable raw manifest cannot be reused under a
  different date window.
- **Table 4** (Pearson correlation with HJ, five panels × eight
  estimators: A exchanges, B subperiods, C size quintiles, D spread
  quintiles, E trading-frequency quintiles). See [TABLE4.md](TABLE4.md).
  After `doit crsp_taq_report`, run `doit table4` to produce one CSV and
  TEX table per panel; the paper's reference values and tolerances live
  in `src/simulations/paper_values_empirical.py`.

### Setting environment variables

You can [export your environment variables](https://stackoverflow.com/questions/43267413/how-to-set-environment-variables-from-env-file)
from your `.env` files like so, if you wish. This can be done easily in a Linux or Mac terminal with the following command:
```bash
set -a  # automatically export all variables
source .env
set +a
```
On Windows (PowerShell):
```powershell
Get-Content .env | ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process') } }
```

### Formatting

This project uses [Ruff](https://docs.astral.sh/ruff/) for linting and formatting Python code.

```bash
# Auto-fix linting issues (e.g., unused imports, undefined names)
ruff check . --fix

# Format code (consistent style, spacing, line length)
ruff format .

# Sort imports, then fix linting issues, then format
ruff format . && ruff check --select I --fix . && ruff check --fix .
```

- `ruff check --fix` applies safe auto-fixes for linting violations
- `ruff format` formats code similar to Black
- `--select I` targets only import sorting rules (isort-compatible)

---

## Repository layout

- The **`_data`** folder holds raw / cached data pulled by the pipeline
  (CRSP, TAQ). It is gitignored — everything in it can be recreated by
  re-running `doit pull` (CRSP daily inputs) and `doit pull_taq` (TAQ
  intraday indicators and master).
- The **`_output`** folder holds generated artifacts (CSVs, TEX tables,
  PDF figures, rendered notebooks). Recreatable from code; gitignored.
- The **`docs`** folder holds the rendered ChartBook site
  (`docs/index.html`). Recreatable from code; also gitignored.
- The **`doit`** Python module is the task runner (`make`-like). Run
  `doit` from the project root to rebuild anything out of date; see
  `dodo.py` for the task graph.
- The **`.env`** file is a per-collaborator container for secrets (WRDS
  credentials) and machine-specific paths. It is gitignored; see
  `.env.example` for the required variables.

### Data and output storage

`_data` and `_output` paths default to inside the repo but can be overridden
via `.env`:

    DATA_DIR=/absolute/path/to/cache
    OUTPUT_DIR=/absolute/path/to/outputs

`settings.py` is the single source of truth for these paths and for analysis
constants like `START_DATE` / `END_DATE` / `TAQ_START_DATE`. Dates are *not*
read from `.env`. The same commit fixes the analysis window and method, but
fresh vendor downloads can differ after historical revisions. Preserve the raw
cache and its extraction manifest when comparing results across collaborators.

Of course, the `_data` directory and `_output` directory can be kept elsewhere
on the machine. To make this easy, the ability to customize these locations is
built in via environment variables defined in the `.env` file, though they can
also simply be defined on the command line or elsewhere. `settings.py` is
responsible for loading these environment variables and doing some
preprocessing on them. It is the entry point for all other scripts to these
definitions.

### Naming conventions

- **`pull_*.py`** scripts fetch data from an external source (WRDS):
  `src/pull_crsp_daily.py` and `src/pull_taq.py`. Each exposes a
  `main()` CLI entry point invoked by `dodo.py`; outputs land in
  `_data/` and are consumed by downstream `clean_*`, `merge_*` and
  `analyze_*` scripts. There is no sibling `load_*.py` wrapper — the
  cleaning scripts read the Parquet caches directly.

### Dependencies and virtual environments

The environment is defined once and locked:

- `pyproject.toml` lists the direct dependencies (only what the code, tests,
  doit tasks, notebooks and ChartBook site use) and the Python version.
- `uv.lock` pins every package, direct and transitive, to an exact version with
  checksums for macOS, Linux and Windows. `.python-version` names the exact Python.
- `requirements.txt` is exported from `uv.lock` for the conda + pip route, and
  `environment.yml` installs Python 3.14.10 plus that file.

To add or upgrade a package, edit `pyproject.toml`, then run:
```bash
uv lock
uv export --frozen --no-hashes --no-emit-project --format requirements-txt > requirements.txt
```
and commit `pyproject.toml`, `uv.lock` and `requirements.txt` together. CI
installs with `uv sync --locked` and fails if `requirements.txt` no longer
matches `uv.lock`.

`pandas` is capped below 3: pandas 3's copy-on-write breaks
`src/estimators/edge_rolling.py`, and Python 3.15 has builds only for pandas 3,
so Python 3.14 is the newest version the current code supports.
