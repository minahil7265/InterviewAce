"""SQL Sandbox MCP server (FastMCP).

Why a separate MCP server: candidate SQL is untrusted input. Running it in its own process,
against a read-only copy of a sample database, keeps the agent process and real data out of
reach. Defence in depth:
  1. only one statement, which must start with SELECT or WITH
  2. database opened in read-only mode (sqlite URI mode=ro)
  3. sqlite authorizer denies every write, schema change, ATTACH and PRAGMA
  4. a progress handler aborts queries that run too long; results are capped in rows

Run standalone:  python mcp_servers/sql_sandbox.py          (stdio, used by the agent)
                 python mcp_servers/sql_sandbox.py --http   (http://localhost:8765/mcp)
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import time
from pathlib import Path

from fastmcp import FastMCP

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "sample_db" / "company.db"
SQL = ROOT / "data" / "sample_db" / "company.sql"
BANK = ROOT / "data" / "question_bank.json"
MAX_ROWS = 50
MAX_SECONDS = 2.0

mcp = FastMCP("InterviewAce SQL Sandbox",
              instructions="Read-only practice database for SQL interview questions. Only SELECT/WITH queries are allowed.")


def ensure_db() -> None:
    if not DB.exists():
        con = sqlite3.connect(DB)
        con.executescript(SQL.read_text(encoding="utf-8"))
        con.commit()
        con.close()


_ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
_RECURSIVE = getattr(sqlite3, "SQLITE_RECURSIVE", 33)
_ALLOWED_ACTIONS.add(_RECURSIVE)


def _authorizer(action, arg1, arg2, dbname, source):
    return sqlite3.SQLITE_OK if action in _ALLOWED_ACTIONS else sqlite3.SQLITE_DENY


def _validate(query: str) -> str:
    q = (query or "").strip().rstrip(";").strip()
    if not q:
        raise ValueError("Empty query.")
    no_strings = re.sub(r"'[^']*'", "''", q)
    if ";" in no_strings:
        raise ValueError("Only one SQL statement is allowed.")
    if not re.match(r"(?is)^\s*(select|with)\b", q):
        raise ValueError("Only SELECT (or WITH ... SELECT) queries are allowed in the sandbox.")
    return q


def _run(query: str, max_rows: int = MAX_ROWS) -> dict:
    ensure_db()
    q = _validate(query)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    deadline = time.monotonic() + MAX_SECONDS
    con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10_000)
    con.set_authorizer(_authorizer)
    try:
        cur = con.execute(q)
        cols = [d[0] for d in cur.description or []]
        rows = cur.fetchmany(max_rows + 1)
    except sqlite3.OperationalError as e:
        msg = str(e)
        if "interrupted" in msg:
            msg = f"Query took longer than {MAX_SECONDS}s and was stopped."
        elif "not authorized" in msg:
            msg = "That operation is not allowed in the read-only sandbox."
        raise ValueError(msg) from None
    finally:
        con.close()
    return {"columns": cols, "rows": [list(r) for r in rows[:max_rows]], "truncated": len(rows) > max_rows}


@mcp.tool
def describe_database() -> dict:
    """List every table in the practice database with its columns and types, plus 3 sample rows per table.
    Call this before writing or reviewing a SQL query so table and column names are exact."""
    ensure_db()
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    out = {}
    try:
        for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            cols = [{"name": c[1], "type": c[2], "pk": bool(c[5])} for c in con.execute(f"PRAGMA table_info({name})")]
            fks = [{"column": f[3], "references": f"{f[2]}.{f[4]}"} for f in con.execute(f"PRAGMA foreign_key_list({name})")]
            sample = [list(r) for r in con.execute(f"SELECT * FROM {name} LIMIT 3")]
            out[name] = {"columns": cols, "foreign_keys": fks, "sample_rows": sample}
    finally:
        con.close()
    return out


@mcp.tool
def run_readonly_query(query: str, max_rows: int = 20) -> dict:
    """Run ONE read-only SQL query (SELECT or WITH) on the practice database and return columns and rows.
    Writes, schema changes and multiple statements are rejected. Returns {"error": ...} on any problem."""
    try:
        return _run(query, max(1, min(int(max_rows), MAX_ROWS)))
    except ValueError as e:
        return {"error": str(e)}


@mcp.tool
def check_query_against_reference(question_id: str, query: str) -> dict:
    """Run the candidate's query and the hidden reference query for a SQL practice question, and report
    whether the result sets match (row order is ignored unless the question asks for a sorted result).
    The reference query itself is never returned."""
    bank = {q["id"]: q for q in json.loads(BANK.read_text(encoding="utf-8"))}
    q = bank.get(question_id)
    if not q or not q.get("reference_query"):
        return {"error": f"{question_id} is not a SQL practice question."}
    try:
        cand = _run(query)
    except ValueError as e:
        return {"matches": False, "error": str(e)}
    ref = _run(q["reference_query"])
    ordered = bool(q.get("order_matters"))
    a = [tuple(r) for r in cand["rows"]]
    b = [tuple(r) for r in ref["rows"]]
    same = a == b if ordered else sorted(map(repr, a)) == sorted(map(repr, b))
    return {"matches": same, "candidate_rows": cand["rows"][:10], "candidate_columns": cand["columns"],
            "expected_row_count": len(b), "candidate_row_count": len(a), "order_matters": ordered}


if __name__ == "__main__":
    ensure_db()
    if "--http" in sys.argv:
        mcp.run(transport="http", host="127.0.0.1", port=8765)
    else:
        mcp.run(show_banner=False)
