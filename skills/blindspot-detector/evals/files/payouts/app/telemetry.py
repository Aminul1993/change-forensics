"""Metrics and the structured logger shared by the payouts service."""

import sentry_sdk
import structlog
from prometheus_client import Counter, Gauge, Histogram

from . import settings

log = structlog.get_logger("payouts")
sentry_sdk.init(dsn=settings.SENTRY_DSN, traces_sample_rate=0.0)

PAYOUTS_PROCESSED = Counter("payouts_processed", "Payouts the bank accepted")
PAYOUT_FAILURES = Counter("payouts_failures", "Payouts the bank did not accept", ["reason"])
BATCH_DURATION = Histogram("payout_batch_duration_seconds", "Time to run one payout batch")
LAST_SUCCESS = Gauge("payouts_last_success_timestamp_seconds", "When the last batch finished")
RECON_MISMATCHES = Counter("payouts_recon_mismatches", "Ledger rows that disagree with the bank statement")
