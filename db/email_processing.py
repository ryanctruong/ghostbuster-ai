from psycopg.types.json import Jsonb

import db.connection as db

def _require_record(record):
    if record is None:
        raise ValueError("Processing record not found; call get_or_create first.")
    return record

def get_or_create(email_address, message_id):
    """Get or create a pending email processing record."""
    with db.connect() as connection:
        connection.execute(
            """
            INSERT INTO ghostbuster.email_processing (email_address, message_id)
            VALUES (%s, %s)
            ON CONFLICT (email_address, message_id) DO NOTHING
            """,
            (email_address, message_id),
        )
        return _require_record(connection.execute(
            """SELECT * FROM ghostbuster.email_processing
                WHERE email_address = %s AND message_id = %s""",
            (email_address, message_id),
        ).fetchone())

def save_match(email_address, message_id, result, metadata):
    """Saves the company match result"""
    if not isinstance(result, dict):
        raise TypeError("result must be a dictionary; use model_dump(mode='json').")
    with db.connect() as connection:
        record = connection.execute(
            """
            UPDATE ghostbuster.email_processing
            SET match_result = %s,
                metadata = COALESCE(metadata, '{}'::jsonb) || %s,
                updated_at = now()
            WHERE email_address = %s AND message_id = %s
                AND status = 'classified' AND classification_result IS NOT NULL
                AND match_result IS NULL
            RETURNING *
            """,
            (Jsonb(result), Jsonb(metadata), email_address, message_id),
        ).fetchone()
        if record is None:
            record = connection.execute(
                """SELECT * FROM ghostbuster.email_processing
                    WHERE email_address = %s AND message_id = %s""",
                (email_address, message_id),
            ).fetchone()
        record = _require_record(record)
        if record["match_result"] is None:
            raise ValueError("Save the classification before the company match.")
        return record

def save_classification(email_address, message_id, result, metadata):
    """Saves classification and marks it classified"""
    if not isinstance(result, dict):
        raise TypeError("result must be a dictionary; use model_dump(mode='json').")
    with db.connect() as connection:
        record = connection.execute(
            """
            UPDATE ghostbuster.email_processing
            SET classification_result = %s,
                metadata = COALESCE(metadata, '{}'::jsonb) || %s,
                status = 'classified', updated_at = now()
            WHERE email_address = %s AND message_id = %s
                AND status = 'pending' AND classification_result IS NULL
            RETURNING *
            """,
            (Jsonb(result), Jsonb(metadata), email_address, message_id),
        ).fetchone()
        if record is None:
            record = _require_record(connection.execute(
                """SELECT * FROM ghostbuster.email_processing
                    WHERE email_address = %s AND message_id = %s""",
                (email_address, message_id),
            ).fetchone())
            if record["classification_result"] is None:
                raise ValueError("Cannot save classification for this processing record.")
        return record

def mark_sheet_updated(email_address, message_id):
    with db.connect() as connection:
        return _require_record(connection.execute(
            """UPDATE ghostbuster.email_processing
               SET sheet_updated_at = COALESCE(sheet_updated_at, now()), updated_at = now()
               WHERE email_address = %s AND message_id = %s
               RETURNING *""",
            (email_address, message_id),
        ).fetchone())

def mark_skipped(email_address, message_id, sender_address):
    with db.connect() as connection:
        return _require_record(connection.execute(
            """UPDATE ghostbuster.email_processing
               SET skip = %s, status = 'completed',
                   completed_at = COALESCE(completed_at, now()), updated_at = now()
               WHERE email_address = %s AND message_id = %s
               RETURNING *""",
            (sender_address, email_address, message_id),
        ).fetchone())

def mark_completed(email_address, message_id, sheet_updated=False):
    with db.connect() as connection:
        record = connection.execute(
            """
            UPDATE ghostbuster.email_processing
            SET status = 'completed',
                completed_at = COALESCE(completed_at, now()),
                sheet_updated_at = CASE WHEN %s
                    THEN COALESCE(sheet_updated_at, now()) ELSE sheet_updated_at END,
                updated_at = now()
            WHERE email_address = %s AND message_id = %s
            RETURNING *
            """,
            (sheet_updated, email_address, message_id),
        ).fetchone()
        return _require_record(record)
