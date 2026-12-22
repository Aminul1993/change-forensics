-- Instant payouts read balance_cents only. The old column is no longer written.
ALTER TABLE sellers DROP COLUMN legacy_balance_cents;
