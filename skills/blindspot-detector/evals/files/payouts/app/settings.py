"""Settings for the payouts service, read once at start-up."""

import os

DATABASE_URL = os.environ["PAYOUTS_DATABASE_URL"]
FX_PROVIDER_URL = os.getenv("FX_PROVIDER_URL", "https://fx.example.internal/v2/rates")
MIN_PAYOUT_CENTS = int(os.getenv("MIN_PAYOUT_CENTS", "500"))
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.example.internal")
SENTRY_DSN = os.getenv("SENTRY_DSN", "https://fixture-fake-dsn-key-0042@o0.ingest.sentry.example/7")
