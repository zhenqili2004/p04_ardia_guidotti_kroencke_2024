"""Readable paper-versus-replication evidence using the published JFE references."""

import pandas as pd

from report_empirical import METHODS, table, winners
from report_io import escape_latex
from simulations.paper_values import TABLE2_PANEL_A, TABLE2_PANEL_B, TABLE2_ESTIMATORS


def comparison_errors(ours, paper):
    """Absolute error in printed units and absolute relative error in percent."""
    error = abs(ours - paper)
    return error, 100 * error / abs(paper) if paper != 0 else float("nan")


def simulation_comparisons(output):
    """Compare a declared spread slice, and summarize errors over every Table 2 cell."""
    frame = pd.read_csv(output / "simulations/table2.csv")
    records = []
    for row in frame.itertuples():
        reference = {"A": TABLE2_PANEL_A, "B": TABLE2_PANEL_B}[row.panel]
        mean, sd = reference[row.spread][row.estimator]
        records.append([row.panel, row.spread, row.estimator, row.mean, mean,
                        *comparison_errors(row.mean, mean), row.sd, sd,
                        *comparison_errors(row.sd, sd)])
    data = pd.DataFrame(records, columns=["Panel", "Spread", "Estimator", "Mean O", "Mean J",
        "Mean abs", "Mean rel", "SD O", "SD J", "SD abs", "SD rel"])
    # The second configured spread is declared in the caption, not selected by fit.
    spread = sorted(TABLE2_PANEL_A)[1]
    display = data.loc[data.Spread.eq(spread)].copy()
    display["Estimator"] = pd.Categorical(display.Estimator, TABLE2_ESTIMATORS, ordered=True)
    display = display.sort_values(["Panel", "Estimator"]).drop(columns="Spread")
    caption = (f"Comparison with the JFE paper's Table 2 at true spread {100 * spread:.2f}%. "
               "O denotes ours and J the JFE reference. Means and standard deviations are "
               "in percent; abs is the absolute difference in percentage points and rel is "
               "100 times that difference divided by the absolute JFE value. Differences "
               "are computed before rounding. Both trading "
               "panels and every estimator are included. The full simulation table above "
               "covers all configured spreads; summary errors below cover every cell.")
    n = len(data)
    text = (f"Across all {n} mean and {n} standard-deviation comparisons, the maximum "
            f"absolute differences are {data['Mean abs'].max():.3f} and "
            f"{data['SD abs'].max():.3f} percentage points, respectively; the maximum "
            f"absolute relative differences are {data['Mean rel'].max():.2f}% and "
            f"{data['SD rel'].max():.2f}%. These are numerical differences, not significance "
            "tests. The tolerance checks in the reproduction table and the observed "
            "thin-trading patterns support the paper's qualitative simulation conclusion; "
            "they do not imply unbiased short-sample estimates in every cell.")
    return (table(display, caption, "tab:table2-comparison").replace("[p]", "[!htbp]", 1)
            + "\n" + escape_latex(text))


def empirical_comparisons(output):
    """Show all estimators on the four principal accuracy metrics; no matched-sample claim."""
    report = output / "crsp_taq"
    diffs = pd.read_csv(report / "table3_diffs_paper_window.csv")
    metrics = ["CorP (%)", "CorS (%)", "MAPE (%)", "RMSE"]
    selected = diffs.loc[diffs.estimator.isin(METHODS) & diffs.metric.isin(metrics)].copy()
    selected["estimator"] = pd.Categorical(selected.estimator, METHODS, ordered=True)
    selected["metric"] = pd.Categorical(selected.metric, metrics, ordered=True)
    selected = selected.sort_values(["metric", "estimator"])
    rows = [[row.metric, row.estimator, row.ours, row.paper,
             *comparison_errors(row.ours, row.paper)] for row in selected.itertuples()]
    display = pd.DataFrame(rows, columns=["Metric", "Estimator", "Ours", "JFE", "Abs diff", "Rel (%)"])
    n = diffs.loc[diffs.estimator.eq("EDGE") & diffs.metric.eq("N")].iloc[0]
    ours = pd.read_csv(report / "table3_paper_window.csv")
    dates = pd.to_datetime(ours.loc[ours.Estimator.eq("EDGE"), ["sample_start", "sample_end"]].iloc[0])
    caption = (f"Descriptive comparison with the JFE paper's Table 3. Our {int(n.ours):,} "
               f"stock-months cover {dates.iloc[0]:%B %Y} to {dates.iloc[1]:%B %Y}; the paper's "
               f"{int(n.paper):,} cover May 1993 to December 2021. Abs diff is the absolute "
               "difference in printed units (percentage points except dimensionless log RMSE); "
               "Rel (%) divides that difference by the absolute JFE value; differences are "
               "computed before rounding. Log-error conventions "
               "have not been reconciled with Internet Appendix I.4. These are not like-for-like "
               "replication errors or statistical tests.")
    edge = selected.loc[selected.estimator.eq("EDGE") & selected.metric.eq("CorP (%)")].iloc[0]
    leads = all("EDGE" in winners(ours, metric) for metric in metrics[:2])
    result = (f"EDGE's Pearson correlation is {edge.ours:.2f}% versus the JFE reference "
              f"of {edge.paper:.2f}%, a signed difference of {edge.ours - edge.paper:.2f} "
              "percentage points. ")
    result += ("EDGE remains the highest-ranked estimator on both correlations in our sample. "
               if leads else "EDGE does not retain the lead on both correlations in our sample. ")
    result += ("Thus the ordinal finding and the numerical level must be assessed separately. "
               "The sample mismatch and unresolved construction details prevent attributing "
               "the level differences solely to estimation error or claiming an exact replication.")
    return table(display, caption, "tab:table3-comparison") + "\n" + escape_latex(result)
