"""Refunds for the support team's refund button. SYNTHETIC TEST DATA."""

from decimal import ROUND_HALF_UP, Decimal

from acme_ledger import post_credit


def refund_invoice(invoice, amount):
    credit = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if credit > invoice["total"]:
        credit = invoice["total"]
    post_credit(invoice["customer_id"], credit)
    return credit
