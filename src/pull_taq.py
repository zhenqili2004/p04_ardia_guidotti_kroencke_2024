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
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from pull_crsp_daily import connect, write_json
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


def extract(conn, sql, params, path):
    """Stream a query to parquet; an interrupted pull never leaves a final file."""
    tmp = path.with_suffix(".parquet.tmp")
    writer, count = None, 0
    try:
        with conn.cursor(name="taq_stream") as cur:
            cur.execute(sql, params)
            while rows := cur.fetchmany(200_000):
                frame = typed(
                    pd.DataFrame.from_records(
                        rows, columns=[c.name for c in cur.description]
                    )
                )
                table = pa.Table.from_pandas(frame, preserve_index=False)
                if writer is None:
                    writer = pq.ParquetWriter(tmp, table.schema, compression="zstd")
                writer.write_table(table)
                count += len(frame)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", type=int, nargs="*", help="Subset of years")
    args = parser.parse_args()
    raw = Path(config("DATA_DIR")) / "taq" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    manifest_path = raw / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    conn = connect()
    try:
        for year in args.years or years():
            bounds = year_bounds(year)
            iid_cols = ", ".join(f"{k} as {v}" for k, v in IID_COLUMNS.items())
            jobs = {
                "iid": (
                    f"select {iid_cols} from taqmsec.wrds_iid_{year} "
                    "where date between %s and %s"
                ),
                "master": master_query(
                    table_columns(conn, "taqmsec", f"mastm_{year}"), year
                ),
                "link": (
                    f"select {', '.join(LINK_COLUMNS)} "
                    "from wrdsapps_link_crsp_taqm.taqmclink "
                    "where date between %s and %s"
                ),
            }
            for name, sql in jobs.items():
                path = raw / f"{name}_{year}.parquet"
                if path.exists() and f"{name}_{year}" in manifest:
                    print(f"cached {path.name}")
                    continue
                n = extract(conn, sql, bounds, path)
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
    if all((raw / f"{n}_{y}.parquet").exists() for n in jobs for y in years()):
        write_json(raw / "complete.json", {"years": list(years())})


if __name__ == "__main__":
    main()
