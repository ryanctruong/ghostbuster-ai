BEGIN;

CREATE SCHEMA IF NOT EXISTS ghostbuster;

CREATE TABLE ghostbuster.mailbox_state (
    email_address TEXT PRIMARY KEY,
    last_history_id NUMERIC(20, 0) CHECK (last_history_id >= 0),
    watch_expires_at TIMESTAMPTZ,
    lock_token UUID,
    lock_expires_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((lock_token IS NULL) = (lock_expires_at IS NULL))
);

CREATE TABLE ghostbuster.email_processing (
    email_address TEXT NOT NULL REFERENCES ghostbuster.mailbox_state(email_address),
    message_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'classified', 'completed')),
    match_result JSONB,
    classification_result JSONB,
    sheet_updated_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (email_address, message_id),
    CHECK ((status = 'completed') = (completed_at IS NOT NULL))
);

COMMIT;
