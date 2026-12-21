"""Billing settings, read once when the module is imported."""

import os

DB_URL = os.environ["BILLING_DB_URL"]
GATEWAY_URL = os.getenv("GATEWAY_URL", "https://payments.example/v1")
GATEWAY_API_KEY = os.getenv("GATEWAY_API_KEY", "fixture-fake-gateway-key-4410")
SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
DISCOUNT_PLUGINS = os.getenv("DISCOUNT_PLUGINS", "billing.plugins_loyalty,billing.plugins_seasonal").split(",")
