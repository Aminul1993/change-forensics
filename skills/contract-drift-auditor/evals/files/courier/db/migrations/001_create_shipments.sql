-- 2024-02-11: initial schema
CREATE TABLE shipments (
    id              BIGSERIAL PRIMARY KEY,
    tracking_code   VARCHAR(20)  NOT NULL UNIQUE,
    reference       VARCHAR(32)  NOT NULL,
    recipient_email VARCHAR(254) NOT NULL,
    status          VARCHAR(16)  NOT NULL DEFAULT 'pending',
    legacy_ref      VARCHAR(40),
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE INDEX shipments_status_idx ON shipments (status);
