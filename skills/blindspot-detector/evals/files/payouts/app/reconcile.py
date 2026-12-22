"""Nightly reconciliation of the ledger against the bank statement."""

from . import db
from .telemetry import RECON_MISMATCHES, log


def reconcile(statement_rows):
    ledger = {row.reference: row.amount_cents for row in db.ledger_rows()}
    mismatches = 0
    for row in statement_rows:
        expected = ledger.get(row.reference)
        if expected is None or expected != row.amount_cents:
            mismatches += 1
            RECON_MISMATCHES.inc()
            log.warning("recon_mismatch", reference=row.reference)
    log.info("recon_finished", mismatches=mismatches)
    return mismatches
