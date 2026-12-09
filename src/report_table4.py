"""Produce Table 4 panels A-E from the eight-estimator CRSP-TAQ sample.

Source: paper Table 4 caption (local SSRN PDF p. 44), and Section 4.5.
Correlations pool stock-months within groups; they are not averages of individual
stock correlations. Group assignments use only observations inside each window.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from analyze_crsp_taq import split_windows
from empirical_sample import TABLE3_METHODS, table3_sample
from report_io import write_json
from settings import (
    CRSP_CORE_END,
    PAPER_SAMPLE_END,
    TAQ_BENCHMARK_END,
    TAQ_BENCHMARK_START,
    config,
)
from simulations.paper_values_empirical import (
    TABLE3_AVAILABLE_ESTIMATORS,
    TABLE3_ESTIMATORS,
    TABLE4_PANEL_B,
    TABLE4_PANEL_B_PEARSON_ABS_TOL,
    TABLE4_PANEL_B_PIN_PERIODS,
    TABLE4_PANELS,
)

METHODS = TABLE3_METHODS
LABELS = list(METHODS.values())
PANELS = {
    "a": "Market exchange",
    "b": "Time period",
    "c": "Market capitalization",
    "d": "Spread size",
    "e": "Trading frequency",
}
KEYS = {
    "a": "exchange",
    "b": "period",
    "c": "size_quintile",
    "d": "spread_quintile",
    "e": "numtrd_quintile",
}
EXCHANGES = {1: "NYSE", 2: "AMEX", 3: "NASDAQ"}


def window_bounds(window):
    end = pd.Timestamp(min(CRSP_CORE_END, TAQ_BENCHMARK_END))
    split = pd.Timestamp(PAPER_SAMPLE_END)
    return {
        "paper_window": (pd.Timestamp(TAQ_BENCHMARK_START), split),
        "extended": (pd.Timestamp(TAQ_BENCHMARK_START), end),
        "post_paper": ((split.to_period("M") + 1).start_time, end),
    }[window]


def quintiles(values):
    """Equal-stock quintile cutoffs; ties stay together in the lower bucket.

    The paper does not specify ties. Do not assign identical values to different
    groups based on row order or PERMNO. Empty buckets are reported explicitly.
    """
    good = values.where(np.isfinite(values)).dropna()
    out = pd.Series(pd.NA, index=values.index, dtype="Int64")
    cuts = (
        good.quantile([0.2, 0.4, 0.6, 0.8]).to_numpy()
        if len(good)
        else np.full(4, np.nan)
    )
    if len(good):
        out.loc[good.index] = np.searchsorted(cuts, good.to_numpy(), side="left") + 1
    return out, cuts


def stock_groups(panel, monthly_size, start, end):
    """One fixed size/spread/trading-frequency assignment per stock and window.

    Size uses the last CRSP monthly-size row, including CRSP months not matched
    to TAQ. Missing size on that row is not backfilled. Spread is the mean of
    monthly HJ; daily trades = sum(monthly trades) / sum(observed TAQ days),
    preserving daily weights rather than averaging monthly averages.
    """
    stocks = pd.Index(sorted(panel.permno.unique()), name="permno")
    size = monthly_size.loc[monthly_size.month.between(start, end)]
    if size.duplicated(["permno", "month"]).any():
        raise ValueError("Duplicate PERMNO-month in monthly size inputs")
    last = (
        size.sort_values(["permno", "month"])
        .groupby("permno")
        .tail(1)
        .set_index("permno")
    )
    members = pd.DataFrame(index=stocks)
    members["last_cap_month"] = last.month.reindex(stocks)
    members["market_cap"] = last.market_cap.reindex(stocks)
    members["market_cap"] = members.market_cap.where(members.market_cap > 0)
    grouped = panel.groupby("permno")
    members["mean_hj"] = grouped.hj.mean().reindex(stocks)
    valid = (
        np.isfinite(panel.n_trades)
        & panel.n_trades.ge(0)
        & np.isfinite(panel.n_taq_days)
        & panel.n_taq_days.gt(0)
    )
    complete = valid.groupby(panel.permno).all()
    totals = grouped[["n_trades", "n_taq_days"]].sum()
    members["mean_daily_trades"] = (totals.n_trades / totals.n_taq_days).where(complete)
    cutoffs = []
    for field, bucket in [
        ("market_cap", "size_quintile"),
        ("mean_hj", "spread_quintile"),
        ("mean_daily_trades", "numtrd_quintile"),
    ]:
        members[bucket], cuts = quintiles(members[field])
        cutoffs.extend(
            dict(
                grouping=bucket,
                quantile=q,
                cutoff=c,
                eligible_stocks=int(members[bucket].notna().sum()),
            )
            for q, c in zip([0.2, 0.4, 0.6, 0.8], cuts)
        )
    return members.reset_index(), pd.DataFrame(cutoffs)


def correlation_row(sub):
    """Same observations for every method, with counts and undefined cells kept."""
    return {
        **{
            label: 100 * sub[col].corr(sub.hj)
            if len(sub) >= 2 and sub[col].nunique() > 1 and sub.hj.nunique() > 1
            else np.nan
            for col, label in METHODS.items()
        },
        "n_stock_months": len(sub),
        "n_stocks": sub.permno.nunique(),
        "n_months": sub.month.nunique(),
        "sample_start": sub.month.min().date().isoformat() if len(sub) else None,
        "sample_end": sub.month.max().date().isoformat() if len(sub) else None,
    }


def period_corr(panel, window="paper_window", end=None):
    """Paper periods plus a separately labeled update; percentages for PR #33."""
    end = pd.Timestamp(end if end is not None else window_bounds(window)[1])
    periods = []
    if window != "post_paper":
        periods = [
            (
                label,
                pd.Timestamp(f"{label[:4]}-01-01"),
                pd.Timestamp(f"{label[-4:]}-12-31"),
            )
            for label in TABLE4_PANEL_B
        ]
        # The paper's sample begins in May, not January, 1993.
        periods[0] = (periods[0][0], pd.Timestamp("1993-05-01"), periods[0][2])
    after = (pd.Timestamp(PAPER_SAMPLE_END).to_period("M") + 1).start_time
    if window != "paper_window" and end >= after:
        periods.append((f"{after.year}-{end.year}", after, end))
    rows = []
    for label, start, stop in periods:
        sub = panel.loc[panel.month.between(start, stop)]
        expected = pd.period_range(start, stop, freq="M")
        actual = pd.PeriodIndex(sub.month.dt.to_period("M").unique()).sort_values()
        status = (
            "unavailable"
            if sub.empty
            else ("complete_period" if actual.equals(expected) else "partial_period")
        )
        rows.append(
            dict(
                period=label,
                **correlation_row(sub),
                coverage_status=status,
                requested_start=start.date().isoformat(),
                requested_end=stop.date().isoformat(),
            )
        )
    return pd.DataFrame(rows)


def build_panels(panel, monthly_size, window):
    """Return all five panels, grouping assignments, cutoffs and sample losses."""
    start, end = window_bounds(window)
    if panel.duplicated(["permno", "month"]).any():
        raise ValueError("Duplicate PERMNO-month in Table 4 input")
    if panel.month.isna().any() or not panel.month.dt.is_month_end.all():
        raise ValueError("Table 4 dates must be nonmissing month-ends")
    if not panel.month.between(start, end).all():
        raise ValueError("Table 4 input contains observations outside its window")
    sample = table3_sample(panel)
    members, cuts = stock_groups(sample, monthly_size, start, end)
    panels = {}
    panels["a"] = pd.DataFrame(
        [
            dict(
                exchange=name,
                **correlation_row(sample.loc[sample.exchange_code == code]),
            )
            for code, name in EXCHANGES.items()
        ]
    )
    panels["b"] = period_corr(sample, window, end)
    losses = []
    assigned_exchange = sample.exchange_code.isin(EXCHANGES)
    losses.append(
        dict(
            panel="a",
            input_stock_months=len(sample),
            included_stock_months=int(assigned_exchange.sum()),
            excluded_stock_months=int((~assigned_exchange).sum()),
        )
    )
    losses.append(
        dict(
            panel="b",
            input_stock_months=len(sample),
            included_stock_months=len(sample),
            excluded_stock_months=0,
        )
    )
    for letter in ["c", "d", "e"]:
        key = KEYS[letter]
        group = sample.permno.map(members.set_index("permno")[key])
        panels[letter] = pd.DataFrame(
            [
                {key: q, **correlation_row(sample.loc[group.eq(q).fillna(False)])}
                for q in range(1, 6)
            ]
        )
        losses.append(
            dict(
                panel=letter,
                input_stock_months=len(sample),
                included_stock_months=int(group.notna().sum()),
                excluded_stock_months=int(group.isna().sum()),
            )
        )
    for letter, frame in panels.items():
        frame.insert(0, "window", window)
        if letter != "b":
            frame["coverage_status"] = np.where(
                frame.n_stock_months > 0, "available_sample", "unavailable"
            )
    return panels, members, cuts, pd.DataFrame(losses)


def reference_group(letter, value):
    if letter in ["a", "b"]:
        return value
    return {"c": "Size", "d": "Spread", "e": "Numtrd"}[letter] + f" quintile {value}"


def paper_differences(panels, window):
    """Keep every discrepancy; only the existing overlapping-period pins get a tolerance."""
    rows = []
    for letter, frame in panels.items():
        for _, row in frame.iterrows():
            group = reference_group(letter, row[KEYS[letter]])
            reference = TABLE4_PANELS[letter].get(group)
            for method in LABELS:
                paper = (
                    reference[TABLE3_ESTIMATORS.index(method)] if reference else np.nan
                )
                comparable = (
                    window == "paper_window"
                    and letter == "b"
                    and group in TABLE4_PANEL_B_PIN_PERIODS
                    and row.coverage_status == "complete_period"
                )
                pinned = comparable and method in TABLE3_AVAILABLE_ESTIMATORS
                basis = (
                    "unavailable"
                    if row.n_stock_months == 0
                    else "no_paper_reference"
                    if reference is None
                    else "overlapping_period"
                    if comparable
                    else "different_sample"
                )
                rows.append(
                    dict(
                        window=window,
                        panel=letter,
                        group=group,
                        estimator=method,
                        ours=row[method],
                        paper=paper,
                        difference_pp=row[method] - paper,
                        comparison_basis=basis,
                        tolerance_pp=TABLE4_PANEL_B_PEARSON_ABS_TOL
                        if pinned
                        else np.nan,
                        within_tolerance=(
                            bool(
                                abs(row[method] - paper)
                                <= TABLE4_PANEL_B_PEARSON_ABS_TOL
                            )
                            if pinned and np.isfinite(row[method])
                            else None
                        ),
                    )
                )
    return pd.DataFrame(rows)


def panel_caption(letter, frame):
    usable = frame.loc[np.isfinite(frame[LABELS]).all(axis=1)]
    wins = int(usable.EDGE.ge(usable[LABELS].max(axis=1)).sum())
    return (
        f"Table 4 panel {letter.upper()}, {PANELS[letter]}, {frame.window.iloc[0]}: "
        f"{int(frame.n_stock_months.sum()):,} stock-months in the reported groups. "
        "Pooled Pearson correlations with HJ are in percent, on the shared eight-method "
        "sample including zeros. "
        f"EDGE leads or ties in {wins} of {len(usable)} groups with all correlations defined. "
        "Unavailable groups are left blank; counts and coverage status accompany the CSV. "
        "Our benchmark begins in October 2003, so full-sample paper values are not like-for-like.\n"
    )


def validate_panels(panels, losses):
    """Check group coverage/accounting independently of the paper's rankings."""
    for letter, frame in panels.items():
        key = KEYS[letter]
        if frame[key].duplicated().any():
            raise ValueError(f"Duplicate groups in Table 4 panel {letter}")
        if letter in "cde" and frame[key].tolist() != list(range(1, 6)):
            raise ValueError(f"Table 4 panel {letter} must report five quintiles")
        if letter == "a" and frame[key].tolist() != list(EXCHANGES.values()):
            raise ValueError("Table 4 panel A must report all three exchanges")
        values = frame[LABELS].to_numpy(dtype=float)
        if (
            np.isinf(values).any()
            or (np.abs(values[np.isfinite(values)]) > 100 + 1e-10).any()
        ):
            raise ValueError("Table 4 correlations must be percentages in [-100, 100]")
        counts = losses.set_index("panel").loc[letter]
        if frame.n_stock_months.sum() != counts.included_stock_months:
            raise ValueError(f"Table 4 panel {letter} group counts do not reconcile")
        if (
            counts.included_stock_months + counts.excluded_stock_months
            != counts.input_stock_months
        ):
            raise ValueError(f"Table 4 panel {letter} exclusions do not reconcile")


def table4_latex(panels):
    """Booktabs fragment with paper-style panel labels and observed maxima bold."""
    lines = [
        r"\begingroup\small\setlength{\tabcolsep}{3pt}",
        r"\begin{tabular}{lrrrrrrrr}",
        r"\toprule",
        " & " + " & ".join(LABELS) + r" \\",
    ]
    for letter, frame in panels.items():
        lines += [
            r"\midrule",
            r"\multicolumn{9}{l}{Panel "
            + letter.upper()
            + ": "
            + PANELS[letter]
            + r"} \\",
            r"\midrule",
        ]
        for _, row in frame.iterrows():
            best = row[LABELS].max()
            cells = []
            for label in LABELS:
                value = row[label]
                cell = "--" if pd.isna(value) else f"{value:.2f}"
                if pd.notna(value) and value == best:
                    cell = r"\textbf{" + cell + "}"
                cells.append(cell)
            group = reference_group(letter, row[KEYS[letter]])
            lines.append(str(group) + " & " + " & ".join(cells) + r" \\")
    return "\n".join(lines + [r"\bottomrule", r"\end{tabular}", r"\endgroup", ""])


def write_table4(panel, monthly_size, out, data_out):
    """Write CSV/LaTeX panels, combined tables and generated comparison captions."""
    out, data_out = Path(out), Path(data_out)
    out.mkdir(parents=True, exist_ok=True)
    data_out.mkdir(parents=True, exist_ok=True)
    marker = out / "table4_validation.json"
    marker.unlink(missing_ok=True)
    result = {
        "passed": True,
        "scope": "output_schema_counts_and_readback",
        "methods": LABELS,
        "windows": {},
    }
    for window, sub in split_windows(panel).items():
        panels, members, cuts, losses = build_panels(sub, monthly_size, window)
        validate_panels(panels, losses)
        members.to_parquet(
            data_out / f"table4_memberships_{window}.parquet", index=False
        )
        cuts.to_csv(out / f"table4_cutoffs_{window}.csv", index=False)
        losses.to_csv(out / f"table4_sample_counts_{window}.csv", index=False)
        combined, captions = [], []
        for letter, frame in panels.items():
            name = f"table4_panel_{letter}_{window}"
            frame.to_csv(out / f"{name}.csv", index=False)
            # Read back each saved table, including all-eight schema and counts.
            pd.testing.assert_frame_equal(
                pd.read_csv(out / f"{name}.csv"),
                frame.where(frame.notna(), np.nan),
                check_dtype=False,
                check_exact=False,
            )
            (out / f"{name}.tex").write_text(table4_latex({letter: frame}))
            caption = panel_caption(letter, frame)
            (out / f"{name}_caption.txt").write_text(caption)
            captions.append(caption)
            joined = frame.rename(columns={KEYS[letter]: "group"}).copy()
            joined.insert(1, "panel", letter.upper())
            combined.append(joined)
        combined = pd.concat(combined, ignore_index=True)
        combined.to_csv(out / f"table4_{window}.csv", index=False)
        (out / f"table4_{window}.tex").write_text(table4_latex(panels))
        (out / f"table4_{window}_caption.txt").write_text("\n".join(captions))
        diffs = paper_differences(panels, window)
        diffs.to_csv(out / f"table4_diffs_{window}.csv", index=False)
        result["windows"][window] = {
            "stock_months": len(table3_sample(sub)),
            "group_rows": len(combined),
            "excluded_stock_months": losses.set_index(
                "panel"
            ).excluded_stock_months.to_dict(),
            "existing_pin_failures": int(diffs.within_tolerance.eq(False).sum()),
        }
    # Passed means outputs were produced and read back consistently, not all
    # correlations matched the paper. Numerical discrepancies remain in diffs.
    write_json(marker, result)
    print(result)
    return result


def main():
    data, out = Path(config("DATA_DIR")), Path(config("OUTPUT_DIR")) / "crsp_taq"
    panel = pd.read_parquet(data / "crsp_taq/panel.parquet")
    size = pd.read_parquet(
        data / "crsp_daily/clean/monthly_size.parquet",
        columns=["permno", "month", "market_cap"],
    )
    write_table4(panel, size, out, data / "crsp_taq")


if __name__ == "__main__":
    main()
