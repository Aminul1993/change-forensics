"""Database access. The connection is opened when this module is imported."""

import psycopg2

from . import settings

_conn = psycopg2.connect(settings.DB_URL)


def fetch_active_customers(billing_day):
    cur = _conn.cursor()
    cur.execute(
        "SELECT id, email, plan, region, started_on, seats FROM customers WHERE billing_day = %s AND active",
        (billing_day,),
    )
    return cur.fetchall()


def save_invoice(invoice):
    cur = _conn.cursor()
    cur.execute(
        "INSERT INTO invoices (number, customer_id, amount_cents, tax_cents, charge_id) VALUES (%s, %s, %s, %s, %s)",
        (invoice["number"], invoice["customer_id"], invoice["amount_cents"], invoice["tax_cents"], invoice["charge_id"]),
    )
    _conn.commit()
