-- 2025-05-20: the old carrier references were migrated into tracking_code
ALTER TABLE shipments DROP COLUMN legacy_ref;
