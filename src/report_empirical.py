"""Generate report evidence and conclusions from saved, aggregate results only."""

import json
from numbers import Integral
from pathlib import Path

import pandas as pd

from empirical_sample import TABLE3_METHODS
from report_io import escape_latex
from settings import CRSP_CORE_END, CRSP_CORE_START, PAPER_SAMPLE_END

WINDOWS = ("paper_window", "extended", "post_paper")
LABELS = {"paper_window": "Available paper window", "extended": "Extended window",
          "post_paper": "Post-paper window"}
METHODS = list(TABLE3_METHODS.values())
PANELS = {"a": ("Exchange", "exchange"), "b": ("Period", "period"),
          "c": ("Size", "size_quintile"), "d": ("Spread", "spread_quintile"),
          "e": ("Trading frequency", "numtrd_quintile")}
EVIDENCE_INPUTS = (
    "taq/validation.json", "taq/validation_table.csv",
    "crsp_monthly/summary.json", "crsp_monthly/validation.json",
    "crsp_monthly/estimator_coverage.csv", "crsp_monthly/sensitivity_comparison.csv",
    "crsp_taq/summary.json", "crsp_taq/sample_counts.csv",
    "crsp_taq/update_validation.json", "crsp_taq/table4_validation.json",
    "crsp_taq/table4_diffs_paper_window.csv", "simulations/mc_bias_rmse.csv",
    "simulations/mc_bias_rmse.pdf", "simulations/mc_distribution.pdf",
    "simulations/table2.csv", "crsp_taq/table3_diffs_paper_window.csv",
)


def caption_latex(text):
    """Escape prose with the shared helper, then typeset known formulas as mathematics."""
    result = escape_latex(text.strip())
    formulas = {
        "MAPE = mean |log S_hat - log HJ| / |log HJ|":
            r"$\mathrm{MAPE}=100\,\operatorname{mean}\!\left("
            r"\frac{|\log\widehat S-\log HJ|}{|\log HJ|}\right)$",
        "RMSE = sqrt(mean (log S_hat - log HJ)^2)":
            r"$\mathrm{RMSE}=\sqrt{\operatorname{mean}"
            r"\!\left[(\log\widehat S-\log HJ)^2\right]}$",
    }
    for plain, math in formulas.items():
        result = result.replace(escape_latex(plain), math)
    return result.replace(escape_latex("S_hat"), r"$\widehat S$")


def table(frame, caption, label):
    """Use a common table font; shrink only oversized tables, never enlarge them."""
    display = frame.copy()
    for column in display:
        if column != "Year":
            display[column] = display[column].map(
                lambda v: f"{v:,}" if isinstance(v, Integral) and not isinstance(v, bool) else v
            )
    return (r"\begin{table}[p]\centering" + "\n"
            + r"\caption{" + caption_latex(caption) + "}\n"
            + r"\label{" + label + "}\n"
            + r"\ReportTable{"
            + display.to_latex(index=False, escape=True, float_format="%.2f", na_rep="--")
            + "}\n" + r"\end{table}" + "\n")


def figure(path, caption, label=None):
    """Include a generated PDF with a prose interpretation."""
    return (r"\begin{figure}[p]\centering" + "\n"
            + r"\includegraphics[width=\textwidth]{" + Path(path).as_posix() + "}\n"
            + r"\caption{" + caption_latex(caption) + "}\n"
            + (r"\label{" + label + "}\n" if label else "")
            + r"\end{figure}" + "\n")


def read_json(output, relative):
    """Load a required pipeline artifact; missing evidence is a build failure."""
    return json.loads((output / relative).read_text())


def winners(frame, metric, minimize=False):
    """Return all tied leaders among the eight estimators, excluding HJ."""
    values = frame.set_index("Estimator").loc[METHODS, metric]
    best = values.min() if minimize else values.max()
    return values.index[values.eq(best)].tolist()


def empirical_macros(output):
    """Generate dates, counts, validation outcomes and limitations for prose."""
    monthly = read_json(output, "crsp_monthly/summary.json")
    validation = read_json(output, "crsp_monthly/validation.json")
    taq = read_json(output, "taq/validation.json")
    windows = read_json(output, "crsp_taq/update_validation.json")
    table4 = read_json(output, "crsp_taq/table4_validation.json")
    values = {
        "ReportCrspStart": CRSP_CORE_START.strftime("%B %Y"),
        "ReportCrspEnd": CRSP_CORE_END.strftime("%B %Y"),
        "ReportPaperEnd": PAPER_SAMPLE_END.strftime("%B %Y"),
        "ReportStockMonths": f"{monthly['months']:,}",
        "ReportCommonMonths": f"{monthly['baseline_common_8']:,}",
        "ReportCalendarMonths": f"{validation['months']:,}",
        "ReportInvalidFactors": f"{monthly['invalid_factor_months']:,}",
        "ReportGapMonths": f"{monthly['months_with_gaps']:,}",
        "ReportLinkCoverage": f"{100 * taq['link_coverage_of_our_matches']:.2f}",
        "ReportHjAboveQs": f"{100 * taq['share_hj_above_qs']:.2f}",
        "ReportMonthlyFailures": str(len(validation['failures'])),
        "ReportUpdateStatus": "passes" if windows["passed"] else "fails",
        "ReportTableFourStatus": "passes" if table4["passed"] else "fails",
        "ReportPinFailures": str(table4["windows"]["paper_window"]["existing_pin_failures"]),
    }
    for window, prefix in (("paper_window", "Paper"), ("extended", "Extended"),
                           ("post_paper", "Post")):
        record = windows["windows"][window]
        for key, suffix in (("first_month", "Start"), ("last_month", "End")):
            values[f"Report{prefix}{suffix}"] = pd.Timestamp(record[key]).strftime("%B %Y")
        values[f"Report{prefix}Count"] = f"{record['stock_months']:,}"
    frames = [pd.read_csv(output / "crsp_taq" / f"table3_{w}.csv") for w in WINDOWS]
    values["ReportCorrelationLeaderWindows"] = str(sum(
        all("EDGE" in winners(frame, metric) for metric in ("CorP (%)", "CorS (%)"))
        for frame in frames
    ))
    values["ReportWindowTotal"] = str(len(WINDOWS))
    post = frames[-1]
    leads = sum("EDGE" in winners(post, metric, low) for metric, low in
                (("CorP (%)", False), ("CorS (%)", False), ("MAPE (%)", True), ("RMSE", True)))
    values["ReportOverviewUpdate"] = (
        "The update preserves EDGE's lead on both correlations and both log-error measures, "
        "although subgroup exceptions remain."
        if leads == 4 else
        "The update does not preserve EDGE's lead on every accuracy measure; the detailed "
        "assessment reports the exceptions."
    )
    return "\n".join("\\newcommand{\\" + key + "}{" + escape_latex(value) + "}"
                     for key, value in values.items()) + "\n"


def validation_exhibits(output):
    """Show threshold checks, annual denominators, attrition and availability."""
    taq = read_json(output, "taq/validation.json")
    thresholds = taq["thresholds"]
    checks = pd.DataFrame([
        ["CRSP stock-months with HJ (%)", 100 * taq["crsp_coverage"],
         ">= " + f"{100 * thresholds['min_coverage']:.2f}", taq["crsp_coverage_pass"]],
        ["WRDS link agreement (%)", 100 * taq["link_agreement"],
         ">= " + f"{100 * thresholds['min_link_agreement']:.2f}", taq["link_agreement_pass"]],
        ["Median effective / quoted spread", taq["median_hj_to_qs"],
         "<= " + f"{thresholds['max_median_hj_to_qs']:.2f}", taq["median_hj_to_qs_pass"]],
    ], columns=["Check", "Observed", "Threshold", "Pass"])
    chunks = [table(checks, "TAQ validation against fixed thresholds. Coverage measures benchmark "
                    "availability among CRSP months with four finite core estimators; "
                    "agreement is conditional on observations "
                    "covered by the independent WRDS link. Neither statistic proves identical "
                    "screening to the paper.", "tab:taq-checks")]
    annual = pd.read_csv(output / "taq/validation_table.csv")
    annual = annual[["year", "crsp", "with_hj", "crsp_coverage_%", "our_matches",
                     "link_agreement_%", "link_coverage_%"]].rename(columns={
        "year": "Year", "crsp": "CRSP months", "with_hj": "With HJ",
        "crsp_coverage_%": "HJ coverage (%)", "our_matches": "Matched days",
        "link_agreement_%": "Agreement (%)", "link_coverage_%": "Link coverage (%)"})
    chunks.append(table(annual, "Annual benchmark validation. HJ coverage uses CRSP stock-months "
                        "with four finite core estimators; "
                        "matched days and independent-link checks use stock-days. High agreement "
                        "coexists with incomplete independent-link coverage, so unchecked matches "
                        "remain a limitation.", "tab:taq-annual"))
    flow = pd.read_csv(output / "crsp_taq/sample_counts.csv")
    flow["step"] = ["CRSP in benchmark window", "TAQ matched", "Finite HJ",
                    "Four finite estimators", "Eight finite estimators"]
    flow.columns = ["Selection step", "Stock-months", "Dropped at step"]
    chunks.append(table(flow, "Sample attrition over the extended window. Losses distinguish "
                        "benchmark matching from finite-estimator availability; valid zero "
                        "estimates remain in the final sample.", "tab:sample-flow"))
    windows = read_json(output, "crsp_taq/update_validation.json")["windows"]
    summary = read_json(output, "crsp_taq/summary.json")
    rows = [[LABELS[w], windows[w]["first_month"][:7], windows[w]["last_month"][:7],
             windows[w]["months"], windows[w]["stock_months"], summary[w]["permnos"]]
            for w in WINDOWS]
    chunks.append(table(pd.DataFrame(rows, columns=["Window", "First", "Last", "Months",
                                                    "Stock-months", "Stocks"]),
                        "Estimation windows on the shared eight-estimator sample. The update "
                        "is reported separately from the available portion of the paper's "
                        "sample, preventing a longer sample from being mistaken for a like-for-like "
                        "replication.", "tab:windows"))
    coverage = pd.read_csv(output / "crsp_monthly/estimator_coverage.csv")
    coverage = coverage.loc[coverage.variant.eq("adjusted_within"),
                            ["method", "eligible", "available", "zero",
                             "available_fraction", "zero_fraction_of_available"]].copy()
    coverage["method"] = coverage.method.str.upper()
    coverage = coverage.set_index("method").reindex(METHODS).reset_index()
    coverage.iloc[:, 4:] *= 100
    coverage.columns = ["Estimator", "Eligible", "Available", "Zero", "Available (%)",
                        "Zero / available (%)"]
    chunks.append(table(coverage, "CRSP-only monthly availability before TAQ matching. "
                        "Final zero estimates are economically distinct from undefined estimates: "
                        "dropping zeros would change both the sample and spread distribution.",
                        "tab:availability"))
    for folder, stem, caption in [("crsp_daily", "coverage", "coverage_caption.txt"),
                                   ("crsp_monthly", "estimator_coverage", "caption.txt"),
                                   ("taq", "coverage", "coverage_caption.txt")]:
        text = (output / folder / caption).read_text()
        if folder == "taq":
            text = (f"HJ is available for {100 * taq['crsp_coverage']:.2f}% of eligible "
                    "CRSP stock-months with four finite core estimators. The JFE paper "
                    "reports matching 99% of CRSP stocks (Section 5.1, p. 9), a different "
                    "unit and denominator; these percentages are not directly comparable. "
                    f"Independent-link agreement is {100 * taq['link_agreement']:.2f}% "
                    "conditional on link coverage. High coverage supports benchmark "
                    "availability, not identical construction to the paper.")
        chunks.append(figure(output / folder / f"{stem}.pdf", text, f"fig:validation-{folder}"))
    return "\n".join(chunks)


def update_assessment(output):
    """Compute leaders and exceptions rather than asserting universal dominance."""
    report = output / "crsp_taq"
    metrics = [("CorP (%)", False), ("CorS (%)", False), ("MAPE (%)", True), ("RMSE", True)]
    frames = {w: pd.read_csv(report / f"table3_{w}.csv") for w in WINDOWS}
    rows = []
    for metric, minimize in metrics:
        rows.append([metric, frames["paper_window"].set_index("Estimator").loc["EDGE", metric],
                     frames["post_paper"].set_index("Estimator").loc["EDGE", metric],
                     ", ".join(winners(frames["post_paper"], metric, minimize))])
    successes = sum("EDGE" in winners(frames["post_paper"], m, low) for m, low in metrics)
    conclusion = (f"In the post-paper sample, EDGE leads or ties on {successes} of "
                  f"{len(metrics)} Table 3 accuracy measures: Pearson and Spearman correlation "
                  "are maximized; log MAPE and log RMSE are minimized. ")
    conclusion += ("The paper's central ranking therefore survives this update on these measures. "
                   if successes == len(metrics) else
                   "The update does not preserve EDGE's lead on every accuracy measure. ")
    old = frames["paper_window"].set_index("Estimator").loc["EDGE", "CorP (%)"]
    new = frames["post_paper"].set_index("Estimator").loc["EDGE", "CorP (%)"]
    conclusion += (f"EDGE's pooled Pearson correlation changes from {old:.2f}% to {new:.2f}%, "
                   f"a change of {new - old:+.2f} percentage points. This is a comparison of "
                   "different periods and samples, not a causal or statistical-significance test.")
    chunks = [escape_latex(conclusion) + "\n",
              table(pd.DataFrame(rows, columns=["Metric", "EDGE paper window", "EDGE post-paper",
                                                "Post-paper leader(s)"]),
                    "Update of Table 3 accuracy measures. Relative ranking and absolute "
                    "accuracy are separate questions: a method can remain best while its "
                    "correlation deteriorates. Log errors exclude zero estimates separately "
                    "for each method, unlike the common sample used for correlations.", "tab:update")]
    rows, exceptions = [], []
    for panel, (label, group) in PANELS.items():
        row = [label]
        for window in WINDOWS:
            frame = pd.read_csv(report / f"table4_panel_{panel}_{window}.csv")
            usable = frame.dropna(subset=METHODS)
            leading = usable.EDGE.ge(usable[METHODS].max(axis=1))
            row.append(f"{int(leading.sum())} / {len(usable)}")
            if window == "post_paper":
                for _, record in usable.loc[~leading].iterrows():
                    best = record[METHODS].max()
                    leaders = [m for m in METHODS if record[m] == best]
                    exceptions.append(f"{label} group {record[group]}: {', '.join(leaders)} "
                                      f"at {best:.2f}% versus EDGE at {record.EDGE:.2f}%")
        rows.append(row)
    chunks.append(escape_latex("Post-paper Table 4 exceptions: " +
                             ("; ".join(exceptions) + "." if exceptions else
                              "none among groups with all correlations defined.")))
    chunks.append(table(pd.DataFrame(rows, columns=["Panel", "Paper window", "Extended", "Post-paper"]),
                        "Groups where EDGE has the highest pooled HJ correlation, including "
                        "ties, divided by groups with all eight correlations defined. Empty "
                        "early periods do not count as wins. Subgroup exceptions qualify any "
                        "claim of universal dominance.", "tab:group-wins"))
    return "\n".join(chunks)


def diagnostic_exhibits(output):
    """Expose sensitivity and existing numerical discrepancies without reinterpreting methods."""
    sensitivity = pd.read_csv(output / "crsp_monthly/sensitivity_comparison.csv")
    sensitivity = sensitivity.loc[sensitivity.method.eq("edge"),
        ["comparison", "paired_months", "median_absolute_difference_bps",
         "p95_absolute_difference_bps", "max_absolute_difference_bps", "fraction_changed"]].copy()
    sensitivity["fraction_changed"] *= 100
    sensitivity.columns = ["Alternative", "Paired months", "Median (bp)", "95th (bp)",
                           "Maximum (bp)", "Changed (%)"]
    chunks = [table(sensitivity, "EDGE sensitivity to raw prices, cross-month lags (boundary), "
                    "suppression of gap-spanning moments (gap), and taking the square root "
                    "of the absolute squared estimate instead of flooring it at zero (edge_abs), "
                    "each versus adjusted "
                    "within-month estimation on matched months. Small typical differences "
                    "can coexist with large outliers; this is a robustness diagnostic, not "
                    "evidence of which undocumented convention the authors used.", "tab:sensitivity")
              .replace("[p]", "[htbp]", 1)]
    pins = pd.read_csv(output / "crsp_taq/table4_diffs_paper_window.csv")
    pins = pins.loc[pins.tolerance_pp.notna(),
                    ["group", "estimator", "ours", "paper", "difference_pp", "tolerance_pp"]]
    pins.columns = ["Period", "Estimator", "Ours (%)", "Paper (%)", "Difference (pp)", "Tolerance (pp)"]
    chunks.append(table(pins, "Existing Table 4 Panel B numerical comparisons for overlapping "
                        "periods. The tolerance was chosen after inspecting results and is "
                        "only an engineering check. Differences beyond it remain visible; "
                        "passing output-schema validation does not resolve these differences.", "tab:pins")
                  .replace("[p]", "[htbp]", 1))
    mc = pd.read_csv(output / "simulations/mc_bias_rmse.csv")
    display = mc[["prob", "estimator", "n_trials", "bias", "rmse"]].copy()
    display[["bias", "rmse"]] *= 10000
    display.columns = ["Trading probability", "Estimator", "Trials", "Bias (bp)", "RMSE (bp)"]
    chunks.append(table(display, "Auxiliary finite-sample Monte Carlo. Bias and RMSE use "
                        "repeated short samples; the paper's Figure 2 instead estimates once "
                        "on a long series. Thin trading can produce substantial dispersion "
                        "even for an estimator with small bias.", "tab:auxiliary-mc"))
    chunks.append(figure(output / "simulations/mc_bias_rmse.pdf",
                          "Auxiliary Monte Carlo bias and RMSE across trading probabilities. "
                          "Compare bias and dispersion separately: a small mean error does "
                          "not ensure accurate individual estimates."))
    chunks.append(figure(output / "simulations/mc_distribution.pdf",
                          "Auxiliary finite-sample estimator distributions in a thin-trading "
                          "regime. Dispersion and concentration near the zero floor explain "
                          "why a long-series result alone does not establish monthly precision."))
    return "\n".join(chunks)
