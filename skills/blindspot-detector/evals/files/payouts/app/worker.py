"""The hourly payout batch."""

import sentry_sdk

from . import bank, db, flags, fx, ledger, notify, settings
from .telemetry import BATCH_DURATION, LAST_SUCCESS, PAYOUT_FAILURES, PAYOUTS_PROCESSED, log


def run_payout_batch(batch_id):
    sellers = db.due_sellers()
    if not sellers:
        return 0
    sent = 0
    with BATCH_DURATION.time():
        for seller in sellers:
            if seller.on_hold:
                continue
            amount = fx.convert(seller.balance_cents, seller.currency, seller.payout_currency)
            if amount < settings.MIN_PAYOUT_CENTS:
                continue
            try:
                if flags.is_enabled("instant_payouts"):
                    reference = bank.send_instant(seller.account, amount, seller.payout_currency)
                else:
                    reference = bank.send(seller.account, amount, seller.payout_currency)
            except bank.BankRejected as error:
                log.error("payout_failed", seller=seller.id, code=error.code)
                PAYOUT_FAILURES.labels(reason="bank_rejected").inc()
                continue
            except bank.BankTimeout:
                log.warning("payout_bank_timeout", seller=seller.id)
                PAYOUT_FAILURES.labels(reason="bank_timeout").inc()
                continue
            except Exception:
                sentry_sdk.capture_exception()
                continue
            ledger.record_payout(batch_id, seller.id, amount, reference)
            notify.send_payout_email(seller, amount)
            PAYOUTS_PROCESSED.inc()
            sent += 1
    LAST_SUCCESS.set_to_current_time()
    log.info("payout_batch_finished", batch=batch_id, sent=sent)
    return sent
