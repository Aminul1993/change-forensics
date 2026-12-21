-- 2024-09-03: priority levels and signature-on-delivery
ALTER TABLE shipments
    ADD COLUMN priority VARCHAR(16) NOT NULL DEFAULT 'standard'
        CHECK (priority IN ('standard', 'express', 'overnight')),
    ADD COLUMN signature_required BOOLEAN NOT NULL DEFAULT FALSE;
