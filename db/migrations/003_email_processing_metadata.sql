BEGIN;

ALTER TABLE ghostbuster.email_processing
    ADD COLUMN IF NOT EXISTS metadata JSONB;

COMMIT;
