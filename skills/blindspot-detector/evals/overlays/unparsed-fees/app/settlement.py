from . import ledger
from .fees import fee_for
from .telemetry import log


def settle(batch_id, seller_id, amount_cents, reference):
    fee = fee_for(seller_id, amount_cents)
    net = amount_cents - fee
    ledger.record_payout(batch_id, seller_id, net, reference)
    log.info("payout_settled", extra={"seller_id": seller_id, "fee_cents": fee})
    return net
