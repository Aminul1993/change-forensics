"""Payout fees. Written for the old Python 2 worker and never ported."""

from . import db


def fee_for(seller_id, amount_cents):
    try:
        rate = db.fetch_fee_rate(seller_id)
        return int(amount_cents * rate)
    except Exception, error:
        print "fee lookup failed for %s: %s" % (seller_id, error)
        return 0
