import json
import base64
import binascii
import traceback
from flask import Flask, request
from flask_cors import CORS

import integrations.gmail as gmail
import services.mailbox_processor as mp
import services.gmail_watch as watch
from db.mailbox_state import MailboxBusyError

app = Flask(__name__)
CORS(app)

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/renew-watch")
def renew_watch():
    try:
        state = watch.watch_mailbox()
    except Exception as error:
        app.logger.error(
            "Watch renewal failed: type=%s http_status=%s sqlstate=%s",
            type(error).__name__,
            getattr(getattr(error, "resp", None), "status", None),
            getattr(error, "sqlstate", None),
        )
        return {"error": "Watch renewal failed; retry later."}, 500
    return {
        "status": "renewed",
        "watch_expires_at": state["watch_expires_at"].isoformat(),
    }, 200

@app.post("/api/process-mail")
def process_mail():
    try:
        envelope = request.get_json(silent=True)
        data = base64.b64decode(envelope["message"]["data"], altchars=b"-_", validate=True)
        notification = json.loads(data)
        email_address = notification["emailAddress"]
        if not isinstance(email_address, str) or not email_address:
            raise ValueError
    except (KeyError, TypeError, ValueError, UnicodeError, binascii.Error):
        return {"error": "Invalid Pub/Sub notification."}, 400

    try:
        gmail_service = gmail.init_service()
        mp.process_mailbox(gmail_service, email_address)
    except MailboxBusyError:
        return {"error": "Mailbox busy; retry later."}, 503
    except Exception as e:
        frames = " -> ".join(
            f"{frame.name}:{frame.lineno}" for frame in traceback.extract_tb(e.__traceback__)
        )
        app.logger.error(
            "Processing failed: type=%s http_status=%s sqlstate=%s frames=%s",
            type(e).__name__,
            getattr(getattr(e, "resp", None), "status", None),
            getattr(e, "sqlstate", None),
            frames,
        )
        return {"error": "Processing failed; retry later."}, 500

    return {"status": "processed"}, 200
