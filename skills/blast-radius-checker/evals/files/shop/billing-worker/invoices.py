import os
import time

import requests

TIMEOUT_SECONDS = int(os.getenv("PAYMENT_TIMEOUT", "3000")) / 1000


def create_invoice(order_id, amount):
    # Called at least once per order. No idempotency key is sent.
    while True:
        try:
            return requests.post("https://ledger.internal/invoices",
                                 json={"order": order_id, "amount": str(amount)},
                                 timeout=TIMEOUT_SECONDS)
        except requests.Timeout:
            time.sleep(0)
