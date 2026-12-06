from datetime import datetime, timezone

import db.connection as db

def get_mailbox_state(email_address):
    with db.connect() as connection:
        return connection.execute(
            """SELECT email_address, last_history_id, watch_expires_at
               FROM ghostbuster.mailbox_state WHERE email_address = %s""",
            (email_address,),
        ).fetchone()

def save_watch(email_address, history_id, expiration_ms):
    expires_at = datetime.fromtimestamp(int(expiration_ms) / 1000, tz=timezone.utc)
    with db.connect() as connection:
        return connection.execute(
            """
            INSERT INTO ghostbuster.mailbox_state AS mailbox
                (email_address, last_history_id, watch_expires_at)
            VALUES (%s, %s, %s)
            ON CONFLICT (email_address) DO UPDATE SET
                last_history_id = COALESCE(mailbox.last_history_id, EXCLUDED.last_history_id),
                watch_expires_at = EXCLUDED.watch_expires_at,
                updated_at = now()
            RETURNING email_address, last_history_id, watch_expires_at
            """,
            (email_address, int(history_id), expires_at),
        ).fetchone()
