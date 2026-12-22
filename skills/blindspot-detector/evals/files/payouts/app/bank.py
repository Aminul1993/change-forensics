"""The bank's payout API."""

import requests

BANK_URL = "https://bank.example.internal/v1"


class BankRejected(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class BankTimeout(Exception):
    pass


def send(account, amount_cents, currency):
    return _post("/payouts", account, amount_cents, currency)


def send_instant(account, amount_cents, currency):
    return _post("/payouts/instant", account, amount_cents, currency)


def _post(path, account, amount_cents, currency):
    try:
        response = requests.post(BANK_URL + path, json={"account": account, "amount": amount_cents,
                                                         "currency": currency}, timeout=10)
    except requests.Timeout:
        raise BankTimeout()
    if response.status_code == 422:
        raise BankRejected(response.json().get("code", "rejected"))
    response.raise_for_status()
    return response.json()["reference"]
