from datetime import datetime, timezone
from contextlib import contextmanager

from psycopg.errors import LockNotAvailable

import db.connection as db

class MailboxBusyError(RuntimeError):
    """Another transaction is already processing this mailbox."""

@contextmanager
def lock_mailbox(email_address):
    with db.connect() as connection:
        try:
            state = connection.execute(
                """SELECT * FROM ghostbuster.mailbox_state
                   WHERE email_address = %s FOR NO KEY UPDATE NOWAIT""",
                (email_address,),
            ).fetchone()
        except LockNotAvailable:
            raise MailboxBusyError("Mailbox is already being processed; retry later.") from None
        yield connection, state

def advance_history(connection, email_address, history_id):
    state = connection.execute(
        """UPDATE ghostbuster.mailbox_state
           SET last_history_id = %s, updated_at = now()
           WHERE email_address = %s AND last_history_id <= %s
           RETURNING *""",
        (int(history_id), email_address, int(history_id)),
    ).fetchone()
    if state is None:
        raise ValueError("Mailbox is missing or the history bookmark would move backwards.")
    return state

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
