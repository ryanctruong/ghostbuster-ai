import json

import integrations.gmail as gmail
import integrations.gemini as gemini
import services.classifier as classifier

MODEL_CLIENT = gemini.init_client()
SERVICE = gmail.create_gmail_client()
RESULTS = gmail.list_unread_messages(SERVICE, max_results=10)

for msg in RESULTS.get("messages", []):
    msg_data = gmail.fetch_message(SERVICE, msg["id"])
    email_obj = gmail.parse_message(msg_data)

    email_metadata = {
        "sender": str(email_obj.get("From", "Unknown Sender")),
        "subject": str(email_obj.get("Subject", "No Subject")),
        "body": gmail.get_message_body(email_obj),
    }

    classification = classifier.classify_email(MODEL_CLIENT, email_metadata)
    print(json.dumps(classification.model_dump(), indent=2, ensure_ascii=False))
