"""Thin wrapper over a psycopg connection pool. Connection details come from settings.DATABASE_URL."""

import secrets

from . import settings

_pool = None


def _connection():
    global _pool
    if _pool is None:
        from psycopg_pool import ConnectionPool

        _pool = ConnectionPool(settings.DATABASE_URL)
    return _pool.connection()


def fetch_all(sql, params):
    with _connection() as conn:
        return conn.execute(sql, params).fetchall()


def fetch_one(sql, params):
    with _connection() as conn:
        return conn.execute(sql, params).fetchone()


def execute(sql, params):
    with _connection() as conn:
        conn.execute(sql, params)


def new_tracking_code():
    return "CR" + secrets.token_hex(8).upper()
