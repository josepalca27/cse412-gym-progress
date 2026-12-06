"""Database helpers
"""
import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor


def get_conn():
    return psycopg2.connect(
        dbname=os.environ.get("PGDATABASE", "gym_progress"),
        user=os.environ.get("PGUSER", "postgres"),
        password=os.environ["PGPASSWORD"],
        host=os.environ.get("PGHOST", "localhost"),
        port=os.environ.get("PGPORT", "5432"),
    )


def query(sql, params=None):
    """Run a SELECT and return a list of dicts (column name -> value)."""
    conn = get_conn()
    try:
        with conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


@contextmanager
def transaction():
    """Use for INSERT / UPDATE / DELETE. Commits at the end, rolls back on an error.

        with db.transaction() as cur:
            cur.execute("UPDATE exercise SET name = %s WHERE exercise_id = %s", (name, ex_id))
    """
    conn = get_conn()
    try:
        with conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
    finally:
        conn.close()


def next_id(cur, table, column):
    """The ID columns have no auto-numbering, so pick the next free number.

    Call it inside `with db.transaction() as cur:`. table/column must be written in the
    code (never typed by a user).
    """
    cur.execute(f"SELECT COALESCE(MAX({column}), 0) + 1 AS n FROM {table}")
    return cur.fetchone()["n"]
