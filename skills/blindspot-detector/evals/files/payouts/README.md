# Payouts

SYNTHETIC TEST DATA. A made-up marketplace payouts service used to test observability audits. No real company,
people, endpoints or credentials.

- `app/worker.py`: the hourly payout batch. Converts each seller's balance, sends it to the bank, records it in the
  ledger and emails the seller.
- `app/fx.py`: exchange rates from the FX provider. `app/bank.py`: the bank's payout API. `app/ledger.py`: the payouts
  ledger in Postgres. `app/notify.py`: payout emails. `app/reconcile.py`: the nightly reconciliation against the bank
  statement. `app/flags.py`: feature flags from `config/flags.yaml`.
- `webhooks/src/handler.ts`: the bank's payment-status webhook.
- `exporter/main.go`: the daily payouts export for the finance team.
- `db/`: migrations and the platform-fee function.
- `ops/`: Prometheus alert rules, Alertmanager routing, a Grafana dashboard, and Terraform for CloudWatch and Datadog.
- `docs/runbooks/payouts-oncall.md`: the on-call runbook.
