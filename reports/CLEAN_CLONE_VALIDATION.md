# Clean-clone validation

The full WRDS-backed pipeline passed on a fresh clone at
[`a588753b7da2d2ffa42b5cfbaee2c599eb98fd4d`](https://github.com/zhenqili2004/p04_ardia_guidotti_kroencke_2024/commit/a588753b7da2d2ffa42b5cfbaee2c599eb98fd4d),
the merge of PR #40. The first run finished on **December 9, 2026, America/Chicago**
(December 10 UTC). An unchanged second invocation skipped every task.
PRs #41–42, which added the cleaned-data notebook and changed the site URL,
were merged later and are **outside this clean-clone validation**.

## Recorded results

| Measurement | Observed result |
|---|---:|
| First invocation, `uv run --locked doit` | Exit 0; 2,645.13 seconds (44 min 5 sec) |
| Test suite, including the WRDS-dependent test | 703 passed; 3 expected failures; no unexpected failures/errors |
| Second invocation, same command and source revision | Exit 0; 0.487 seconds; 30 tasks skipped, none executed |
| Entire clone, allocated disk space | 6,977,692 KiB = 6.65 GiB |
| Data within that total | 6,004,784 KiB = 5.73 GiB |
| Python environment within that total | 927,644 KiB = 0.88 GiB |
| Generated outputs within that total | 18,664 KiB |
| Generated site within that total | 19,376 KiB |
| Report | 32-page PDF; final LaTeX log has no unresolved references |
| Tracked checkout after both invocations | Clean |

Disk measurements use `du -sk`; component rows are included in the total, not
additional storage. The total excludes uv's external cache and the existing TeX
installation. Allow 10–12 GiB of additional free space for another clone and
temporary working files. This is headroom, not a measured peak-disk requirement.

The first timing includes downloads, transformations, simulations, notebook
execution, tests, site rendering and report compilation. It excludes Git cloning,
`uv sync`, credential setup, ChartBook trust and the TeX repair. It was measured
by macOS `/usr/bin/time -lp` under `caffeinate -i`. The environment was macOS
15.7.4 on arm64, Python 3.14.10, uv 0.13.13 and an existing TinyTeX/TeX Live 2023
installation with its `pdflatex` format rebuilt. Runtime depends on hardware,
network conditions and WRDS load; it is not a performance guarantee.

The second invocation used the same project environment and data/output paths.
The default uv cache directory was not writable in the second run's environment,
so `UV_CACHE_DIR` alone was redirected to a writable temporary directory. That
initial blocked attempt never started `doit` and is not the successful second
run. The successful invocation was timed around its subprocess with Python's
`time.monotonic`; its time is not measured with the first run's resource wrapper.
Matplotlib also reported a temporary-cache fallback. Neither required a source
change or caused a pipeline task to execute.

## Evidence and interpretation

- [Machine-readable record](validation/clean_clone_a588753.json): extracted
  timings, exit codes, test counts, task names, disk measurements and SHA-256
  hashes of the original logs and key generated artifacts.
- [Second-run task transcript](validation/second_run_a588753.txt): task-status
  lines extracted verbatim from the successful second invocation.
- Full original logs are kept locally by the author;
  private paths and the full logs are not published. The committed record
  contains no credentials or proprietary price observations.

The clone started with no reused `_data`, `_output` or doit state. WRDS inputs
were downloaded into the new clone. Existing account credentials, installed TeX
and package caches were reused: this was a clean repository/data test, not a
fresh operating-system installation. Both invocations used the same recorded
commit, and the tracked checkout remained clean.

The three expected failures are existing Table 4 Panel B ROLL/HJ Pearson
correlation checks:

| Period | Ours (%) | JFE (%) | Difference (percentage points) |
|---|---:|---:|---:|
| 2008–2011 | 49.50 | 43.70 | +5.80 |
| 2012–2015 | 41.10 | 29.24 | +11.86 |
| 2016–2021 | 26.93 | 22.11 | +4.82 |

They exceed the existing 3-percentage-point engineering tolerance and remain
marked `xfail`. The tolerance was set after initial results; it is not a
preregistered acceptance threshold. Successful pipeline reproduction does not
resolve these discrepancies or establish that every paper value matches. No
estimator, benchmark, tolerance or expected-failure marker was changed for this
validation. EDGE remains the highest-correlation method in these periods.

## Setup checks

Follow the [README Quick Start](../README.md#quick-start) in a new clone. Do not
copy or symlink prior `_data`, `_output` or doit state. Leave `DATA_DIR` and
`OUTPUT_DIR` unset/commented in `.env`; remove inherited path overrides before
setup in a fresh shell:

```bash
unset DATA_DIR OUTPUT_DIR UV_PROJECT_ENVIRONMENT BASE_DIR TEXFORMATS PYTHONPATH
uv sync --locked
```

Configure the WRDS username and existing account credentials as in the README,
then run these from the new clone:

```bash
uv run --locked python src/pull_crsp_daily.py --check
uv run --locked chartbook trust --render  # recommended
```

The CRSP check does not test all TAQ subscriptions. ChartBook render trust is
recommended rather than required for the default in-clone paths. In chartbook
0.6.0, `doit` captures the site's output, so the noninteractive render does not
prompt and can read files within an untrusted clone. Untrusted rendering cannot
read files outside that folder: grant render trust for each checkout when
`DATA_DIR` or `OUTPUT_DIR` points outside it. Trust also avoids the prompt when
running `chartbook docs build` directly at a terminal. The recorded run used
render trust; it did not establish that an untrusted default-path build fails.

On the tested TinyTeX installation, `fmtutil-user --byfmt pdflatex` failed with
`-user mode but path setup is -sys type`. Its user/system format directories
were identical. The successful repair was:

```bash
fmtutil-sys --byfmt pdflatex
```

No `sudo` was needed because that TinyTeX installation was user-owned. This is
an installation-specific repair, not a required update of every TeX system.
A small document loading the report's packages was then compiled successfully
with `latexmk` before beginning the downloads.

## Repeat the two-run check (macOS)

After setup, use the same Terminal window for both invocations. Store the logs
outside the clone and keep the Mac plugged in with its lid open:

```bash
run_logs="$(mktemp -d "$(dirname "$PWD")/clean_clone_logs.XXXXXX")"
git rev-parse HEAD | tee "$run_logs/commit.txt"
set -o pipefail

caffeinate -i /usr/bin/time -lp uv run --locked doit \
  2>&1 | tee "$run_logs/first.log"
first_exit=$?
printf '%s\n' "$first_exit" | tee "$run_logs/first.exit"
```

**Continue only if `first.exit` contains `0`.** If it fails, preserve the log
and downloads and diagnose the error; do not label the failed attempt a pass.
Once it succeeds, do not edit, pull commits, delete outputs or reset doit state
between the two invocations:

```bash
caffeinate -i /usr/bin/time -lp uv run --locked doit \
  2>&1 | tee "$run_logs/second.log"
second_exit=$?
printf '%s\n' "$second_exit" | tee "$run_logs/second.exit"

du -sk . _data _output .venv docs | tee "$run_logs/disk_usage_kib.txt"
git status --short | tee "$run_logs/git_status.txt"
printf 'Logs: %s\n' "$run_logs"
```

Require exit 0 from both runs, `-- task_name` for every task in the second log,
no `.  task_name` execution lines, and a clean tracked checkout. Confirm the
report and site exist at the paths in the README. If anything reruns, retain
the evidence and investigate its dependencies. The number of tasks may grow
after the recorded revision; do not require exactly 30 on later revisions.
Record any later validation against its own commit rather than overwriting the
historical result above.

## Final grading-revision check (outstanding)

Once the team's final changes are merged, keep the original evidence and use
the same validated clone for an incremental check of the grading revision.
With a clean checkout on `main`, run `git pull --ff-only origin main`, then
repeat the two logged invocations above in a new logs directory, recording
the new commit first. Keep the downloaded inputs, outputs and doit state.

The first invocation should execute the tasks affected by intervening changes,
including the new CRSP/TAQ tour notebook; inspect its actual task-status lines.
The unchanged second invocation should skip every task. Add a dated record for
that commit with both exit codes, timings and executed/skipped task lists.
Label it an incremental validation using the previously downloaded inputs,
not a second clean-clone download. This follow-up has not been performed as
part of the historical validation recorded here.
