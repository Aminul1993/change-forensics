"""The payouts ledger."""

import psycopg2

from . import db
from .telemetry import log


def record_payout(batch_id, seller_id, amount_cents, reference):
    with db.connection() as conn, conn.cursor() as cur:
        try:
            cur.execute(
                "INSERT INTO payouts (batch_id, seller_id, amount_cents, bank_reference, fee_cents) "
                "VALUES (%s, %s, %s, %s, apply_platform_fee(%s))",
                (batch_id, seller_id, amount_cents, reference, amount_cents),
            )
        except psycopg2.IntegrityError:
            log.debug("duplicate_payout_ignored", seller=seller_id, batch=batch_id)
            return
        cur.execute("UPDATE sellers SET balance_cents = balance_cents - %s WHERE id = %s", (amount_cents, seller_id))
