"""Pull the Part C TAQ inputs from WRDS: daily effective spreads and identifiers.

Three annual extracts, all from Daily TAQ (``taqmsec``) and its WRDS link:

* ``iid_YYYY``: WRDS Intraday Indicators (``taqmsec.wrds_iid_YYYY``). These are
  the Holden-Jacobsen (2014) daily spreads that the paper uses as its benchmark.
  Spreads are proportions (0.01 = 1%), matching the Part B panel.
* ``master_YYYY``: the Daily TAQ master (``taqmsec.mastm_YYYY``), which maps each
  symbol to its CUSIP on each date. This is the paper's TAQ-side identifier.
* ``link_YYYY``: WRDS's own CRSP-TAQ link (``wrdsapps_link_crsp_taqm.taqmclink``).
  Used only as an independent reconciliation of our match, never to make it.

Credentials follow Part B: WRDS_USERNAME plus ~/.pgpass, no prompts.

Caching
-------
``manifest.json`` records each extract's ``query`` and ``bounds``. A file is
treated as cached only when both match the current plan; otherwise it is
re-pulled. ``iid`` and ``link`` queries are deterministic from the constants
below, so their SQL is compared exactly. ``master``'s SQL depends on WRDS's
per-year column layout, so only its bounds are compared. If every file in the
plan is already cached, the WRDS connection is skipped entirely, so edits to
unrelated ``file_dep`` (``settings.py``, ``pull_crsp_daily.py``) do not log in
to WRDS or run schema queries when there is nothing to pull.

Retries
-------
If WRDS cancels a query or drops the connection, that file is pulled again on
a new connection (``pull_crsp_daily.with_retries``). Files already written stay
cached, so a rerun after a pull that still fails resumes where it stopped.
"""

import argparse
import functools
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from pull_crsp_daily import connect, with_retries, write_json
from settings import TAQ_BENCHMARK_END, TAQ_BENCHMARK_START, config

IID_COLUMNS = {
    "date": "date",
    "sym_root": "sym_root",
    "sym_suffix": "sym_suffix",
    "total_trade": "n_trades",
    "effectivespread_percent_ave": "es_ave",
    "effectivespread_percent_dw": "es_dw",
    "effectivespread_percent_sw": "es_sw",
    "quotedspread_percent_tw": "qs_tw",
}
LINK_COLUMNS = ["date", "sym_root", "sym_suffix", "permno", "ncusip", "match_lvl"]
STRINGS = {"sym_root", "sym_suffix", "cusip", "ncusip"}
INTEGERS = {"permno", "n_trades", "match_lvl"}
JOB_NAMES = ("iid", "master", "link")


def years():
    return range(TAQ_BENCHMARK_START.year, TAQ_BENCHMARK_END.year + 1)


def table_columns(conn, schema, table):
    """Column names of a WRDS table; the master schema changes across years."""
    with conn.cursor() as cur:
        cur.execute(
            "select column_name from information_schema.columns "
            "where table_schema = %s and table_name = %s",
            (schema, table),
        )
        return {row[0] for row in cur.fetchall()}


def iid_query(year):
    iid_cols = ", ".join(f"{k} as {v}" for k, v in IID_COLUMNS.items())
    return (
        f"select {iid_cols} from taqmsec.wrds_iid_{year} where date between %s and %s"
    )


def link_query(year):
    return (
        f"select {', '.join(LINK_COLUMNS)} "
        "from wrdsapps_link_crsp_taqm.taqmclink "
        "where date between %s and %s"
    )


def master_query(columns, year):
    """Select date, symbol root/suffix and CUSIP whatever the year's layout is.

    Older masters carry separate root/suffix columns (``sym_*`` or ``symbol_*``),
    which are sometimes empty; from 2018 only ``symbol_15`` ("ROOT SUFFIX",
    space separated) exists. Prefer the separate columns and fall back to
    splitting ``symbol_15``.
    """
    if {"symbol_15", "cusip", "date"} - columns:
        raise RuntimeError(f"taqmsec.mastm_{year} lacks symbol_15/CUSIP columns.")
    split_root = "split_part(symbol_15, ' ', 1)"
    split_suffix = "nullif(split_part(symbol_15, ' ', 2), '')"
    roots = [c for c in ("sym_root", "symbol_root") if c in columns]
    suffixes = [c for c in ("sym_suffix", "symbol_suffix") if c in columns]
    root = f"coalesce({', '.join([*roots, split_root])})"
    suffix = (
        f"case when coalesce({', '.join(roots)}) is not null "
        f"then coalesce({', '.join(suffixes)}) else {split_suffix} end"
        if roots and suffixes
        else split_suffix
    )
    return (
        f"select distinct date, {root} as sym_root, {suffix} as sym_suffix, cusip "
        f"from taqmsec.mastm_{year} where date between %s and %s"
    )


def typed(frame):
    """Give every chunk the same schema so the parquet writer accepts it."""
    for col in frame:
        if col in STRINGS:
            frame[col] = frame[col].astype("string")
        elif col == "date":
            frame[col] = pd.to_datetime(frame[col])
        elif col in INTEGERS:
            frame[col] = pd.to_numeric(frame[col]).astype("Int64")
        else:
            frame[col] = pd.to_numeric(frame[col]).astype("float64")
    return frame


def extract(conn, sql, params, path, allow_empty=False):
    """Stream a query to parquet; an interrupted pull never leaves a final file.

    Zero rows is an error unless ``allow_empty``, in which case an empty file
    with the query's columns is written. That is used for WRDS's CRSP-TAQ link,
    which can lag TAQ, so its latest years may be empty; it only feeds the
    reconciliation check.
    """
    tmp = path.with_suffix(".parquet.tmp")
    writer, count = None, 0
    try:
        with conn.cursor(name="taq_stream") as cur:
            cur.execute(sql, params)
            while rows := cur.fetchmany(200_000):
                columns = [c.name for c in cur.description]
                frame = typed(pd.DataFrame.from_records(rows, columns=columns))
                table = pa.Table.from_pandas(frame, preserve_index=False)
                if writer is None:
                    writer = pq.ParquetWriter(tmp, table.schema, compression="zstd")
                writer.write_table(table)
                count += len(frame)
            if writer is None and allow_empty and cur.description:
                empty = typed(pd.DataFrame(columns=[c.name for c in cur.description]))
                table = pa.Table.from_pandas(empty, preserve_index=False)
                writer = pq.ParquetWriter(tmp, table.schema, compression="zstd")
        if writer is None:
            raise RuntimeError(f"Query for {path.name} returned zero rows.")
        writer.close()
        writer = None
        tmp.replace(path)
    finally:
        if writer is not None:
            writer.close()
        tmp.unlink(missing_ok=True)
    return count


def year_bounds(year):
    start = max(TAQ_BENCHMARK_START, datetime(year, 1, 1))
    end = min(TAQ_BENCHMARK_END, datetime(year, 12, 31))
    return start.date(), end.date()


def is_cached(path, entry, expected_bounds, expected_sql=None):
    """True iff the file exists AND the manifest's recorded fingerprint matches.

    ``expected_sql=None`` means the current SQL is not known without a WRDS
    connection (the master query depends on the per-year column layout); only
    bounds are compared in that case. When ``expected_sql`` is given, both
    must match for the file to count as cached.
    """
    if not path.exists() or entry is None:
        return False
    if entry.get("bounds") != [str(b) for b in expected_bounds]:
        return False
    if expected_sql is not None and entry.get("query") != expected_sql:
        return False
    return True


def plan_pulls(target_years, manifest, raw):
    """Decide which (year, name) extracts need pulling, without touching WRDS.

    Returns a list of (year, name, expected_sql_or_None, bounds) jobs to run.
    An empty list means every file is already cached with the right fingerprint
    and the caller can skip connecting entirely.
    """
    pending = []
    for year in target_years:
        bounds = year_bounds(year)
        expected = {"iid": iid_query(year), "link": link_query(year), "master": None}
        for name in JOB_NAMES:
            path = raw / f"{name}_{year}.parquet"
            entry = manifest.get(f"{name}_{year}")
            if is_cached(path, entry, bounds, expected[name]):
                print(f"cached {path.name}")
                continue
            pending.append((year, name, expected[name], bounds))
    return pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", type=int, nargs="*", help="Subset of years")
    args = parser.parse_args()
    raw = Path(config("DATA_DIR")) / "taq" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    manifest_path = raw / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    target_years = list(args.years) if args.years else list(years())

    pending = plan_pulls(target_years, manifest, raw)
    if not pending:
        # Nothing to pull — do not connect to WRDS.
        if all((raw / f"{n}_{y}.parquet").exists() for n in JOB_NAMES for y in years()):
            write_json(raw / "complete.json", {"years": list(years())})
        return

    conn = connect()
    try:
        for year, name, sql, bounds in pending:
            path = raw / f"{name}_{year}.parquet"
            if name == "master":
                # master's SQL needs a WRDS connection; now that we have one,
                # check if the current SQL plus bounds match the manifest.
                lookup = functools.partial(
                    table_columns, schema="taqmsec", table=f"mastm_{year}"
                )
                columns, conn = with_retries(
                    lookup, conn, connect, f"the columns of mastm_{year}"
                )
                sql = master_query(columns, year)
                entry = manifest.get(f"{name}_{year}")
                if is_cached(path, entry, bounds, sql):
                    print(f"cached {path.name}")
                    continue
            job = functools.partial(
                extract, sql=sql, params=bounds, path=path, allow_empty=name == "link"
            )
            n, conn = with_retries(job, conn, connect, path.name)
            manifest[f"{name}_{year}"] = {
                "rows": n,
                "query": sql,
                "bounds": [str(b) for b in bounds],
                "retrieved": datetime.now(timezone.utc).isoformat(),
            }
            write_json(manifest_path, manifest)
            print(f"{path.name}: {n:,} rows")
    finally:
        conn.close()
    if all((raw / f"{n}_{y}.parquet").exists() for n in JOB_NAMES for y in years()):
        write_json(raw / "complete.json", {"years": list(years())})


if __name__ == "__main__":
    main()
