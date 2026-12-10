"""Assemble existing report sections and generated empirical exhibits, then compile.

All empirical numbers and captions come from the current output files. Staging
under OUTPUT_DIR keeps source reports unchanged and supports directory overrides.
"""

from pathlib import Path
import subprocess

import pandas as pd

from empirical_sample import TABLE3_METHODS
from report_empirical import (
    EVIDENCE_INPUTS, WINDOWS, diagnostic_exhibits, empirical_macros,
    caption_latex, figure, table, update_assessment, validation_exhibits,
)
from report_io import write_latex_caption
from report_comparisons import empirical_comparisons, simulation_comparisons
from settings import config

ROOT = Path(__file__).resolve().parents[1]


def report_inputs(output):
    """List every generated input, shared by the builder and doit dependency graph."""
    empirical = output / "crsp_taq"
    paths = [output / name for name in EVIDENCE_INPUTS]
    paths += [output / "simulations" / name for name in
              ("simulations_macros.tex", "table2.tex", "figure2.pdf", "figure3.pdf")]
    paths += [output / "extension" / f"fig_{name}.pdf" for name in
              ("splitting_bias", "rho_hat_vs_truth", "reliability_trades",
               "reliability_precision", "prob_thinning")]
    paths += [output / "extension" / f"tab_{name}.tex" for name in
              ("splitting", "rho_hat", "verdicts", "paper_design")]
    paths += [output / "extension/extension_macros.tex"]
    paths += [empirical / f"table3_{w}{suffix}" for w in WINDOWS
              for suffix in (".csv", "_caption.txt")]
    paths += [empirical / f"table4_{w}.tex" for w in WINDOWS]
    paths += [empirical / f"table4_panel_{p}_{w}.csv" for w in WINDOWS for p in "abcde"]
    paths += [empirical / f"table4_sample_counts_{w}.csv" for w in WINDOWS]
    paths += [empirical / f"{fig}{suffix}" for fig in ("fig4", "fig5", "fig5_extended")
              for suffix in (".pdf", "_caption.txt")]
    paths += [output / folder / name for folder, names in (
        ("crsp_daily", ("coverage.pdf", "coverage_caption.txt")),
        ("crsp_monthly", ("estimator_coverage.pdf", "caption.txt")),
        ("taq", ("coverage.pdf", "coverage_caption.txt"))) for name in names]
    return paths


def empirical_exhibits(output):
    """Label every exhibit and flush floats between clearly separated sample windows."""
    report = output / "crsp_taq"
    chunks = [r"\subsection{Correlation through time: the paper's Figure 4}"]
    chunks.append(figure(report / "fig4.pdf", (report / "fig4_caption.txt").read_text(),
                         "fig:empirical-fig4").replace("[p]", "[!htbp]", 1))
    chunks.append(r"\clearpage")
    labels = {"paper_window": "paper window", "extended": "extended window",
              "post_paper": "post-paper window"}
    for window in WINDOWS:
        chunks.append(r"\subsection{" + labels[window].capitalize() + "}")
        frame = pd.read_csv(report / f"table3_{window}.csv")
        columns = ["Estimator", "N", "Mean (%)", "Med (%)", "Sd (%)", "CorP (%)",
                   "CorS (%)", "MAPE (%)", "RMSE", "FNPE (%)"]
        caption = (f"Reproduction of the paper's Table 3, {labels[window]}. "
                   + (report / f"table3_{window}_caption.txt").read_text())
        chunks.append(table(frame[columns], caption, f"tab:table3-{window}")
                      .replace("[p]", "[!htbp]", 1))
        if window != "post_paper":
            stem = "fig5" if window == "paper_window" else "fig5_extended"
            caption = (f"Reproduction of the paper's Figure 5, {labels[window]}. "
                       + (report / f"{stem}_caption.txt").read_text())
            chunks.append(figure(report / f"{stem}.pdf", caption, f"fig:empirical-{stem}")
                          .replace("[p]", "[!htbp]", 1))
        chunks.append(r"\clearpage")
        counts = pd.read_csv(report / f"table4_sample_counts_{window}.csv").set_index("panel")
        wins = []
        for panel in "abcde":
            frame = pd.read_csv(report / f"table4_panel_{panel}_{window}.csv")
            methods = list(TABLE3_METHODS.values())
            usable = frame.dropna(subset=methods)
            count = int(usable.EDGE.ge(usable[methods].max(axis=1)).sum())
            wins.append(f"{count} of {len(usable)}")
        caption = (
            f"Reproduction of the paper's Table 4, {labels[window]}. Pooled Pearson "
            "correlations with HJ in percent; columns are the eight estimators and bold "
            "marks the observed maximum. "
            f"EDGE leads or ties in {', '.join(wins)} defined groups in panels A--E, respectively. "
            f"Panel C excludes {int(counts.loc['c', 'excluded_stock_months']):,} stock-months "
            "for unavailable final size. Early unavailable periods are blank; comparisons "
            "with the paper's full sample are descriptive."
        )
        content = (report / f"table4_{window}.tex").read_text().replace(r"\begingroup\small", r"\begingroup\footnotesize")
        chunks.append(
            r"\begin{table}[p]\centering" + "\n"
            + r"\caption{" + caption_latex(caption) + "}\n"
            + r"\label{tab:table4-" + window + "}\n"
            + r"\ReportTable{" + content + "}\n" + r"\end{table}" + "\n"
            + r"\clearpage"
        )
    return "\n".join(chunks)


def assemble_report(output):
    """Stage all report inputs without requiring LaTeX or modifying source files."""
    output = Path(output).resolve()
    missing = [str(p) for p in report_inputs(output) if not p.is_file()]
    if missing:
        raise FileNotFoundError("Missing report inputs; run the pipeline first: " + ", ".join(missing))
    stage = output / "report"
    stage.mkdir(parents=True, exist_ok=True)
    for source in sorted((ROOT / "reports").glob("*.tex")):
        (stage / source.name).write_text(source.read_text().replace("../_output/", output.as_posix() + "/"))
    (stage / ".latexmkrc").write_text((ROOT / "reports/.latexmkrc").read_text())
    # Keep escaped standalone captions available for reuse in report sections.
    for source in report_inputs(output):
        if source.suffix == ".txt":
            target = stage / "captions" / source.relative_to(output).with_suffix(".tex")
            target.parent.mkdir(parents=True, exist_ok=True)
            write_latex_caption(source, target)
    (stage / "empirical_macros.tex").write_text(empirical_macros(output))
    (stage / "simulation_comparisons.tex").write_text(simulation_comparisons(output))
    (stage / "empirical_comparisons.tex").write_text(empirical_comparisons(output))
    (stage / "validation_exhibits.tex").write_text(validation_exhibits(output))
    (stage / "empirical_exhibits.tex").write_text(empirical_exhibits(output))
    (stage / "update_assessment.tex").write_text(update_assessment(output))
    (stage / "diagnostic_exhibits.tex").write_text(diagnostic_exhibits(output))
    return stage


def main():
    stage = assemble_report(config("OUTPUT_DIR"))
    subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "replication_report.tex"],
        cwd=stage, check=True,
    )


if __name__ == "__main__":
    main()
