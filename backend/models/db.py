"""MySQL connection lifecycle and small query helpers."""

import mysql.connector
from flask import current_app, g


class DictConnection:
    """Expose dictionary cursors by default to match the model layer."""

    def __init__(self, connection):
        self._connection = connection

    def cursor(self):
        return self._connection.cursor(dictionary=True)

    def __getattr__(self, name):
        return getattr(self._connection, name)


def get_connection():
    """Return this Flask application context's connection to smart_canteen."""
    connection = getattr(g, "_mysql_connection", None)
    if connection is None or not connection.is_connected():
        raw_connection = mysql.connector.connect(
            host=current_app.config["MYSQL_HOST"],
            port=current_app.config["MYSQL_PORT"],
            user=current_app.config["MYSQL_USER"],
            password=current_app.config["MYSQL_PASSWORD"],
            database=current_app.config["MYSQL_DB"],
            connection_timeout=current_app.config["MYSQL_CONNECT_TIMEOUT"],
            charset=current_app.config["MYSQL_CHARSET"],
            autocommit=False,
        )
        connection = DictConnection(raw_connection)
        g._mysql_connection = connection
    return connection


def close_connection(_error=None):
    """Close the request-scoped MySQL connection, if one was opened."""
    connection = g.pop("_mysql_connection", None)
    if connection is not None:
        connection.close()


def get_db_info():
    """Return the configured database label for the admin database page."""
    return f"MySQL Server ({current_app.config['MYSQL_DB']})"


def fetch_all(sql, params=()):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(sql, params)
        return list(cursor.fetchall())
    finally:
        cursor.close()


def fetch_one(sql, params=()):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        cursor.close()


def scalar(sql, params=(), default=0):
    row = fetch_one(sql, params)
    if not row:
        return default
    value = next(iter(row.values()))
    return default if value is None else value


def execute(sql, params=()):
    """Run one write statement and commit. Returns its inserted id."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(sql, params)
        connection.commit()
        return cursor.lastrowid
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
