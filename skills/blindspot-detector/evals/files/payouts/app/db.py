"""Postgres access for the payouts service."""

import contextlib
from collections import namedtuple

import psycopg2

from . import settings

Seller = namedtuple("Seller", "id email account balance_cents currency payout_currency on_hold")
LedgerRow = namedtuple("LedgerRow", "reference amount_cents")


@contextlib.contextmanager
def connection():
    conn = psycopg2.connect(settings.DATABASE_URL)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def due_sellers():
    with connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, email, account, balance_cents, currency, payout_currency, on_hold FROM sellers "
                    "WHERE balance_cents > 0")
        return [Seller(*row) for row in cur.fetchall()]


def ledger_rows():
    with connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT bank_reference, amount_cents FROM payouts WHERE created_at > now() - interval '2 days'")
        return [LedgerRow(*row) for row in cur.fetchall()]
