"""Pricing rules. Pure arithmetic, except that the tax table is loaded from disk at import."""

import json
import os
from decimal import ROUND_HALF_UP, Decimal

_HERE = os.path.dirname(__file__)

with open(os.path.join(_HERE, "data", "tax_rates.json"), encoding="utf-8") as handle:
    TAX_TABLE = json.load(handle)


def prorate(monthly_cents, days_used, days_in_month):
    """Charge for the days used in a partial month, rounding down."""
    if days_in_month <= 0:
        raise ValueError("days_in_month must be positive")
    if days_used >= days_in_month:
        return monthly_cents
    if days_used <= 0:
        return 0
    return monthly_cents * days_used // days_in_month


def apply_discount(amount_cents, percent, cap_cents=None):
    discount = amount_cents * percent // 100
    if cap_cents is not None and discount > cap_cents:
        discount = cap_cents
    return max(amount_cents - discount, 0)


def tax_for(region, amount_cents):
    rate = TAX_TABLE.get(region, TAX_TABLE["default"])
    return int((Decimal(amount_cents) * Decimal(str(rate))).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
