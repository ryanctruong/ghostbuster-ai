BEGIN;

ALTER TABLE ghostbuster.email_processing
    ADD COLUMN skip TEXT;

COMMIT;
