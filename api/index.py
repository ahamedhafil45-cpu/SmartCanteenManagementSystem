import os
import re
import shutil
import sqlite3
import sys
from datetime import date, datetime
from decimal import Decimal

BACKEND_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "backend")
)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


def _use_sqlite_demo_fallback():
    mysql_host = os.environ.get("MYSQL_HOST", "").strip()
    return bool(os.environ.get("VERCEL")) and mysql_host in ("", "localhost", "127.0.0.1")


if _use_sqlite_demo_fallback():
    import models.db as db_mod
    from flask import g

    SRC_DB = os.path.join(BACKEND_DIR, "smart_canteen.db")
    TMP_DB = "/tmp/smart_canteen.db"

    def _adapt_sql(sql):
        sql = re.sub(r"%s", "?", sql)
        sql = re.sub(r"GROUP_CONCAT\((.+?)\s+SEPARATOR\s+('[^']*')\)", r"GROUP_CONCAT(\1, \2)", sql, flags=re.I)
        return sql

    def _adapt_params(params):
        out = []
        for p in params:
            if isinstance(p, Decimal):
                out.append(float(p))
            elif isinstance(p, (datetime, date)):
                out.append(p.isoformat(sep=" ") if isinstance(p, datetime) else p.isoformat())
            else:
                out.append(p)
        return tuple(out)

    class _CursorWrapper:
        def __init__(self, cur):
            self._cur = cur

        def execute(self, sql, params=()):
            return self._cur.execute(_adapt_sql(sql), _adapt_params(params))

        def executemany(self, sql, seq):
            adapted = [_adapt_params(p) for p in seq]
            return self._cur.executemany(_adapt_sql(sql), adapted)

        def fetchone(self):
            row = self._cur.fetchone()
            return dict(row) if row is not None else None

        def fetchall(self):
            return [dict(r) for r in self._cur.fetchall()]

        def __getattr__(self, name):
            return getattr(self._cur, name)

    class _ConnWrapper:
        def __init__(self, conn):
            self._conn = conn

        def cursor(self):
            return _CursorWrapper(self._conn.cursor())

        def is_connected(self):
            return True

        def __getattr__(self, name):
            return getattr(self._conn, name)

    def _get_sqlite_conn():
        conn = getattr(g, "_sqlite_connection", None)
        if conn is None:
            if not os.path.exists(TMP_DB) and os.path.exists(SRC_DB):
                shutil.copyfile(SRC_DB, TMP_DB)
            raw = sqlite3.connect(TMP_DB, check_same_thread=False)
            raw.row_factory = sqlite3.Row
            raw.create_function("HOUR", 1, lambda v: int(str(v)[11:13]) if v and len(str(v)) >= 13 else 0)
            raw.create_function("CURDATE", 0, lambda: date.today().isoformat())
            raw.create_function("NOW", 0, lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            raw.create_function("DATE", 1, lambda v: str(v)[:10] if v else "")
            raw.create_function("CONCAT", -1, lambda *args: "".join(str(a or "") for a in args))
            raw.create_function("FIELD", -1, lambda val, *opts: opts.index(val) + 1 if val in opts else 0)
            conn = _ConnWrapper(raw)
            g._sqlite_connection = conn
        return conn

    def _close_sqlite_conn(_error=None):
        conn = g.pop("_sqlite_connection", None)
        if conn is not None:
            conn.close()

    db_mod.get_connection = _get_sqlite_conn
    db_mod.close_connection = _close_sqlite_conn

from app import app  # noqa: E402, F401