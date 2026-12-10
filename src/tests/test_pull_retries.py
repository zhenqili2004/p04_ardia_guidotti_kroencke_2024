"""Tests for the WRDS pulls' retry of a cancelled query or dropped connection.

On 2026-12-09 a full clean-clone run stopped twice in ``pull_taq``: once with
"canceling statement due to conflict with recovery" and once with "SSL
connection has been closed unexpectedly". These tests check, without WRDS, that

1. ``with_retries`` pulls a file again on a new connection after either error,
   closes the old connection, and returns the new one;
2. it gives up after ``PULL_ATTEMPTS`` tries, never retries other errors, and
   never retries a failed reconnect (so a bad password cannot repeat logins);
3. ``pull_taq.main`` and ``pull_crsp_daily.main`` use it: the interrupted file
   is pulled again, every other file once, and the run completes.
"""

import json
import sys
from datetime import datetime

import psycopg2
import psycopg2.errors
import pytest

import pull_crsp_daily
import pull_taq
from crsp_schema import candidates
from pull_crsp_daily import PULL_ATTEMPTS, with_retries

RECOVERY = "canceling statement due to conflict with recovery\nDETAIL:  User was holding a relation lock for too long."
SSL_DROP = "SSL connection has been closed unexpectedly"


class FakeConnection:
    """Stands in for a psycopg2 connection: numbered, and records being closed."""

    opened = 0

    def __init__(self, close_error=None):
        FakeConnection.opened += 1
        self.number = FakeConnection.opened
        self.closed = False
        self.close_error = close_error

    def close(self):
        self.closed = True
        if self.close_error:
            raise self.close_error

    def cursor(self, name=None):
        return FakeCursor()


class FakeCursor:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, *args):
        pass


def failing_job(errors, result="done"):
    """A job that raises each error in turn, then returns ``result``; it records the connections it was given."""
    errors = list(errors)
    seen = []

    def job(conn):
        seen.append(conn)
        if errors:
            raise errors.pop(0)
        return result

    return job, seen


def test_retries_on_a_new_connection_after_recovery_conflict_and_ssl_drop(capsys):
    first = FakeConnection()
    reconnects, sleeps = [], []

    def reconnect():
        reconnects.append(FakeConnection())
        return reconnects[-1]

    job, seen = failing_job(
        [
            psycopg2.errors.SerializationFailure(RECOVERY),
            psycopg2.OperationalError(SSL_DROP),
        ]
    )
    result, conn = with_retries(
        job, first, reconnect, "iid_2013.parquet", pause=7, sleep=sleeps.append
    )
    assert result == "done"
    assert conn is reconnects[-1] and len(reconnects) == 2
    assert seen == [first, reconnects[0], reconnects[1]]
    assert first.closed and reconnects[0].closed and not conn.closed
    assert sleeps == [7, 7]
    out = capsys.readouterr().out
    assert "iid_2013.parquet: canceling statement due to conflict with recovery." in out
    assert "attempt 2 of 3" in out and "attempt 3 of 3" in out
    assert "DETAIL" not in out  # one line per retry


def test_gives_up_after_the_last_attempt():
    reconnects = []

    def reconnect():
        reconnects.append(FakeConnection())
        return reconnects[-1]

    job, seen = failing_job([psycopg2.OperationalError(SSL_DROP)] * PULL_ATTEMPTS)
    with pytest.raises(psycopg2.OperationalError, match="SSL connection"):
        with_retries(
            job, FakeConnection(), reconnect, "link_2021.parquet", sleep=lambda s: None
        )
    assert len(seen) == PULL_ATTEMPTS
    assert len(reconnects) == PULL_ATTEMPTS - 1


@pytest.mark.parametrize(
    "error",
    [
        RuntimeError("Query for iid_2013.parquet returned zero rows."),
        psycopg2.ProgrammingError("syntax error"),
    ],
)
def test_other_errors_are_not_retried(error):
    def reconnect():
        raise AssertionError("must not reconnect")

    job, seen = failing_job([error])
    with pytest.raises(type(error)):
        with_retries(job, FakeConnection(), reconnect, "x", sleep=lambda s: None)
    assert len(seen) == 1


def test_a_failed_reconnect_is_not_retried():
    calls = []

    def reconnect():
        calls.append(1)
        raise psycopg2.OperationalError(
            'password authentication failed for user "jdoe"'
        )

    job, _ = failing_job([psycopg2.OperationalError(SSL_DROP)] * PULL_ATTEMPTS)
    with pytest.raises(psycopg2.OperationalError, match="password authentication"):
        with_retries(job, FakeConnection(), reconnect, "x", sleep=lambda s: None)
    assert calls == [1]


def test_closing_a_dead_connection_does_not_stop_the_retry():
    dead = FakeConnection(
        close_error=psycopg2.InterfaceError("connection already closed")
    )
    job, _ = failing_job([psycopg2.InterfaceError("connection already closed")])
    result, conn = with_retries(job, dead, FakeConnection, "x", sleep=lambda s: None)
    assert result == "done" and dead.closed and conn is not dead


def test_taq_main_pulls_the_interrupted_file_again(tmp_path, monkeypatch):
    connections = []

    def connect():
        connections.append(FakeConnection())
        return connections[-1]

    pulled = []

    def extract(conn, sql, params, path, allow_empty=False):
        pulled.append(path.name)
        if pulled.count(path.name) == 1 and path.name == "iid_2003.parquet":
            raise psycopg2.OperationalError(SSL_DROP)
        path.write_bytes(b"parquet")
        return 5

    monkeypatch.setattr(sys, "argv", ["pull_taq.py"])
    monkeypatch.setattr(pull_taq, "config", lambda key, **kwargs: str(tmp_path))
    monkeypatch.setattr(pull_taq, "years", lambda: [2003])
    monkeypatch.setattr(pull_taq, "connect", connect)
    monkeypatch.setattr(pull_taq, "extract", extract)
    monkeypatch.setattr(
        pull_taq, "table_columns", lambda conn, schema, table: ["sym_root"]
    )
    monkeypatch.setattr(pull_taq, "master_query", lambda columns, year: "select master")
    monkeypatch.setattr(pull_crsp_daily, "RETRY_PAUSE_SECONDS", 0)

    pull_taq.main()

    raw = tmp_path / "taq" / "raw"
    assert pulled == [
        "iid_2003.parquet",
        "iid_2003.parquet",
        "master_2003.parquet",
        "link_2003.parquet",
    ]
    assert len(connections) == 2 and connections[0].closed and connections[1].closed
    manifest = json.loads((raw / "manifest.json").read_text())
    assert sorted(manifest) == ["iid_2003", "link_2003", "master_2003"]
    assert json.loads((raw / "complete.json").read_text()) == {"years": [2003]}


def test_crsp_main_pulls_the_interrupted_file_again(tmp_path, monkeypatch):
    connections = []

    def connect():
        connections.append(FakeConnection())
        return connections[-1]

    pulled = []

    def extract(conn, sql, params, path):
        pulled.append((path.name, params["start"], params["end"]))
        if path.name == "daily_2000.parquet" and len(pulled) == 2:
            raise psycopg2.errors.SerializationFailure(RECOVERY)
        path.write_bytes(b"parquet")
        return 3

    legacy = candidates("legacy")[0]
    monkeypatch.setattr(sys, "argv", ["pull_crsp_daily.py", "--source", "legacy"])
    monkeypatch.setattr(pull_crsp_daily, "config", lambda key, **kwargs: str(tmp_path))
    monkeypatch.setattr(pull_crsp_daily, "connect", connect)
    monkeypatch.setattr(pull_crsp_daily, "inventory", lambda conn: {})
    monkeypatch.setattr(pull_crsp_daily, "choose_source", lambda columns, mode: legacy)
    monkeypatch.setattr(pull_crsp_daily, "extract", extract)
    monkeypatch.setattr(pull_crsp_daily, "CRSP_EXTRACT_START", datetime(2000, 1, 1))
    monkeypatch.setattr(pull_crsp_daily, "CRSP_CORE_START", datetime(2000, 1, 1))
    monkeypatch.setattr(pull_crsp_daily, "CRSP_CORE_END", datetime(2000, 12, 31))
    monkeypatch.setattr(pull_crsp_daily, "RETRY_PAUSE_SECONDS", 0)

    pull_crsp_daily.main()

    year = (datetime(2000, 1, 1), datetime(2000, 12, 31))
    assert pulled == [
        ("identifier_history.parquet", *year),
        ("daily_2000.parquet", *year),
        ("daily_2000.parquet", *year),
    ]
    assert len(connections) == 2 and all(c.closed for c in connections)
    manifest = json.loads(
        (tmp_path / "crsp_daily" / "raw" / "manifest.json").read_text()
    )
    assert manifest["files"]["daily_2000.parquet"]["rows"] == 3
