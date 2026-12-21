# Legacy billing

SYNTHETIC TEST DATA. A made-up subscription billing service used to test seam analysis. No real company, people
or credentials.

- `billing/invoice.py`: the monthly invoice run. About 40 lines that price, tax, number, render, charge, store and
  email every invoice.
- `billing/pricing.py`: pricing rules; the only module with tests (`tests/test_pricing.py`).
- `billing/gateway.py`, `billing/db.py`, `billing/notifications.py`: the payment provider, Postgres and SMTP.
- `billing/plugins.py`: discount plugins loaded by name from `DISCOUNT_PLUGINS`.
- `billing/retry.py`: retries for declined charges.
- `web/checkout.js`: the checkout page. `worker/sync.go`: copies payments into the ledger.
