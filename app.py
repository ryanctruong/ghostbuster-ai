import json
import base64
import binascii
from flask import Flask, request
from flask_cors import CORS

import integrations.gmail as gmail
import services.mailbox_processor as mp
from db.mailbox_state import MailboxBusyError

app = Flask(__name__)
CORS(app)

@app.get("/api/health")
def health():
    return {"status": "ok"}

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
        return {"error": "Processing failed; retry later."}, 500

    return {"status": "processed"}, 200
