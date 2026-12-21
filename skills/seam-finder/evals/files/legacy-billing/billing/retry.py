"""Retries for declined charges, with exponential backoff and jitter."""

import random
import time

from .gateway import PaymentDeclined, PaymentGateway

MAX_ATTEMPTS = 4


def retry_charge(customer_id, amount_cents, key, attempt=1):
    try:
        return PaymentGateway.instance().charge(customer_id, amount_cents, key)
    except PaymentDeclined as error:
        return handle_decline(customer_id, amount_cents, key, attempt, error)


def handle_decline(customer_id, amount_cents, key, attempt, error):
    if attempt >= MAX_ATTEMPTS or error.code == "card_blocked":
        return None
    time.sleep(2 ** attempt + random.uniform(0, 1))
    return retry_charge(customer_id, amount_cents, key, attempt + 1)
