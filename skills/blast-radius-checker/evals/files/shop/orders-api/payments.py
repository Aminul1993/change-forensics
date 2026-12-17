import os

import requests

PAYMENT_TIMEOUT = int(os.environ.get("PAYMENT_TIMEOUT", "3000"))


def charge(order, card_token):
    return requests.post(
        "https://payments.internal/charge",
        json={"order": order.pk, "token": card_token},
        timeout=PAYMENT_TIMEOUT / 1000,
    )
