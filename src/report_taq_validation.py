"""Data validation for the TAQ benchmark: match coverage, reconciliation, sanity.

Checks against knowledge outside our own code, with tolerances fixed before
the full data were examined:

* Coverage: share of Part B stock-months in the window that receive an HJ
  benchmark. The paper matches 99% of CRSP stocks; we require at least 95%.
* Reconciliation: on our CUSIP + ticker matches that WRDS's independently
  built taqmclink also covers, it must name the same PERMNO at least 99% of
  the time. (taqmclink omits some security types, so its coverage of our
  matches is reported separately rather than counted as disagreement.)
* Economic identity: an effective spread should not systematically exceed the
  quoted spread (trades execute at or inside the quotes), so the median ratio
  HJ / quoted must be at most 1.

Writes a table, a coverage figure with captions, and ``validation.json``; the
pytest suite asserts the recorded results when the data are present.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from merge_crsp_taq import load_crsp_months  # noqa: E402
from pull_crsp_daily import write_json  # noqa: E402
from report_io import write_chart_html  # noqa: E402
from settings import config  # noqa: E402

MIN_COVERAGE = 0.95
MIN_LINK_AGREEMENT = 0.99
MAX_MEDIAN_HJ_TO_QS = 1.0


def coverage_by_month(crsp, hj):
    """Part B common-sample stock-months and how many have a finite HJ."""
    c = crsp.loc[crsp.common_sample.astype(bool), ["permno", "month"]]
    h = hj.loc[hj.hj.notna(), ["permno", "month"]].assign(has_hj=True)
    m = c.merge(h, on=["permno", "month"], how="left")
    m["has_hj"] = m.has_hj.notna()
    out = m.groupby("month").agg(crsp=("permno", "size"), with_hj=("has_hj", "sum"))
    out["share"] = out.with_hj / out.crsp
    return out


def link_metrics(recon: pd.DataFrame) -> dict:
    """Aggregate link reconciliation across years.

    Returns ``agreement`` and ``coverage`` with the same denominators the
    per-year table uses, so ``build_validation_table`` and this function
    cannot drift apart. ``agreement`` is same_permno / in_wrds_link (the
    denominator the paper's §5.1 agreement comparison implies: only matches
    the WRDS link actually covers). ``coverage`` is in_wrds_link /
    our_matches (the share of our matches the link reaches).
    """
    in_wrds = float(recon.in_wrds_link.sum())
    our = float(recon.our_matches.sum())
    return {
        "agreement": float(recon.same_permno.sum() / in_wrds) if in_wrds else float("nan"),
        "coverage": float(in_wrds / our) if our else float("nan"),
    }


def build_validation_table(
    counts: pd.DataFrame, yearly_coverage: pd.DataFrame, recon: pd.DataFrame
) -> pd.DataFrame:
    """Combine per-year match counts, CRSP coverage, and link reconciliation.

    ``link_agreement_%`` uses ``in_wrds_link`` as its denominator so the
    per-year table and the aggregate reported in ``validation.json`` use the
    same definition (``link_metrics`` above). An earlier version used
    ``our_matches`` as the denominator, which conflated agreement with the
    link's coverage of our matches and made the yearly table disagree with
    the aggregate by tens of percentage points. ``link_coverage_%`` reports that coverage
    separately, as TAQ_BENCHMARK.md §5 promises.
    """
    table = (
        counts.set_index("year")
        .join(yearly_coverage)
        .join(recon.set_index("year")[["our_matches", "in_wrds_link", "same_permno"]])
    )
    table["link_agreement_%"] = 100 * table.same_permno / table.in_wrds_link
    table["link_coverage_%"] = 100 * table.in_wrds_link / table.our_matches
    return table


def main():
    data, report = Path(config("DATA_DIR")), Path(config("OUTPUT_DIR")) / "taq"
    report.mkdir(parents=True, exist_ok=True)
    hj = pd.read_parquet(data / "taq" / "benchmark" / "hj_monthly.parquet")
    crsp = load_crsp_months(data / "crsp_daily" / "monthly")
    cov = coverage_by_month(crsp, hj)
    cov.to_csv(report / "coverage_by_month.csv")

    counts = pd.read_csv(report / "match_counts.csv")
    recon = pd.read_csv(report / "link_reconciliation.csv")
    yearly = cov.groupby(cov.index.year)[["crsp", "with_hj"]].sum()
    yearly["crsp_coverage_%"] = 100 * yearly.with_hj / yearly.crsp
    table = build_validation_table(counts, yearly, recon)
    table.to_csv(report / "validation_table.csv")

    ratio = (hj.hj / hj.qs).where(hj.qs > 0).dropna()
    coverage = cov.with_hj.sum() / cov.crsp.sum()
    link = link_metrics(recon)
    results = {
        "crsp_coverage": float(coverage),
        "crsp_coverage_pass": bool(coverage >= MIN_COVERAGE),
        "link_agreement": link["agreement"],
        "link_agreement_pass": bool(link["agreement"] >= MIN_LINK_AGREEMENT),
        "link_coverage_of_our_matches": link["coverage"],
        "median_hj_to_qs": float(ratio.median()),
        "median_hj_to_qs_pass": bool(ratio.median() <= MAX_MEDIAN_HJ_TO_QS),
        "share_hj_above_qs": float((ratio > 1).mean()),
        "thresholds": {
            "min_coverage": MIN_COVERAGE,
            "min_link_agreement": MIN_LINK_AGREEMENT,
            "max_median_hj_to_qs": MAX_MEDIAN_HJ_TO_QS,
        },
    }
    write_json(report / "validation.json", results)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(cov.index, cov.crsp, label="Part B common-sample stock-months", lw=1)
    ax.plot(cov.index, cov.with_hj, label="with HJ benchmark", lw=1)
    ax.set_ylabel("Stock-months per month")
    ax2 = ax.twinx()
    ax2.plot(cov.index, 100 * cov.share, color="gray", ls=":", label="share (%)")
    ax2.set_ylabel("Share with HJ (%)")
    ax2.set_ylim(0, 105)
    ax.legend(loc="lower left", frameon=False)
    fig.tight_layout()
    fig.savefig(report / "coverage.pdf")
    write_chart_html(fig, report / "coverage.html")
    plt.close(fig)
    (report / "coverage_caption.txt").write_text(
        f"Part B stock-months with all four estimators and the subset matched to "
        f"a Daily TAQ HJ benchmark, {cov.index.min():%B %Y} to "
        f"{cov.index.max():%B %Y}. Overall {100 * coverage:.1f}% are matched "
        f"(paper: 99%); WRDS's independent link agrees with our PERMNO on "
        f"{100 * link['agreement']:.2f}% of matches, and the median HJ-to-quoted "
        f"ratio is {ratio.median():.2f}, so the benchmark behaves like an "
        f"effective spread."
    )
    print(results)


if __name__ == "__main__":
    main()
