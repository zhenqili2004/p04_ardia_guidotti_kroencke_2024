"""Assemble existing report sections and generated empirical exhibits, then compile.

All empirical numbers and captions come from the current output files. Staging
under OUTPUT_DIR keeps source reports unchanged and supports directory overrides.
"""

from pathlib import Path
import subprocess

import pandas as pd

from empirical_sample import TABLE3_METHODS
from settings import config

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ("paper_window", "extended", "post_paper")


def latex_text(text):
    """Escape plain generated captions without interpreting them as LaTeX."""
    replacements = {
        "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
        "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
        "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(c, c) for c in text.strip())


def empirical_exhibits(output):
    """Render the three-window tables and the empirical/coverage figures."""
    report = output / "crsp_taq"
    chunks = []
    labels = {"paper_window": "paper window", "extended": "extended window",
              "post_paper": "post-paper window"}
    for window in WINDOWS:
        frame = pd.read_csv(report / f"table3_{window}.csv")
        columns = ["Estimator", "N", "Mean (%)", "Med (%)", "Sd (%)", "CorP (%)",
                   "CorS (%)", "MAPE (%)", "RMSE", "FNPE (%)"]
        table = frame[columns].to_latex(index=False, escape=True, float_format="%.2f", na_rep="--")
        caption = (report / f"table3_{window}_caption.txt").read_text()
        chunks.append(
            r"\begin{table}[p]\centering" + "\n"
            + r"\caption{Table 3, " + labels[window] + ". " + latex_text(caption) + "}\n"
            + r"\resizebox{\textwidth}{!}{" + table + "}\n" + r"\end{table}" + "\n"
        )
        counts = pd.read_csv(report / f"table4_sample_counts_{window}.csv").set_index("panel")
        wins = []
        for panel in "abcde":
            frame = pd.read_csv(report / f"table4_panel_{panel}_{window}.csv")
            methods = list(TABLE3_METHODS.values())
            usable = frame.dropna(subset=methods)
            count = int(usable.EDGE.ge(usable[methods].max(axis=1)).sum())
            wins.append(f"{count} of {len(usable)}")
        caption = (
            f"Table 4, {labels[window]}. Pooled Pearson correlations with HJ in percent; "
            "columns are the eight estimators and bold marks the observed maximum. "
            f"EDGE leads or ties in {', '.join(wins)} defined groups in panels A--E, respectively. "
            f"Panel C excludes {int(counts.loc['c', 'excluded_stock_months']):,} stock-months "
            "for unavailable final size. Early unavailable periods are blank; comparisons "
            "with the paper's full sample are descriptive."
        )
        table = (report / f"table4_{window}.tex").read_text()
        chunks.append(
            r"\begin{table}[p]\centering" + "\n"
            + r"\caption{" + latex_text(caption) + "}\n"
            + r"\resizebox{0.88\textwidth}{!}{" + table + "}\n" + r"\end{table}" + "\n"
        )
    for folder, figure, caption in [
        ("crsp_taq", "fig4", "fig4_caption.txt"),
        ("crsp_taq", "fig5", "fig5_caption.txt"),
        ("crsp_taq", "fig5_extended", "fig5_extended_caption.txt"),
        ("crsp_daily", "coverage", "coverage_caption.txt"),
        ("crsp_monthly", "estimator_coverage", "caption.txt"),
        ("taq", "coverage", "coverage_caption.txt"),
    ]:
        text = (output / folder / caption).read_text()
        chunks.append(
            r"\begin{figure}[p]\centering" + "\n"
            + r"\includegraphics[width=\textwidth]{" + (output / folder / f"{figure}.pdf").as_posix() + "}\n"
            + r"\caption{" + latex_text(text) + "}\n" + r"\end{figure}" + "\n"
        )
    return "\n".join(chunks)


def main():
    output = Path(config("OUTPUT_DIR")).resolve()
    stage = output / "report"
    stage.mkdir(parents=True, exist_ok=True)
    for name in ["replication_report.tex", "simulations.tex", "empirical.tex", "extension.tex"]:
        text = (ROOT / "reports" / name).read_text()
        (stage / name).write_text(text.replace("../_output/", output.as_posix() + "/"))
    (stage / "empirical_exhibits.tex").write_text(empirical_exhibits(output))
    subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "replication_report.tex"],
        cwd=stage, check=True,
    )


if __name__ == "__main__":
    main()
