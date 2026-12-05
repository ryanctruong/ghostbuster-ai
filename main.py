import json
import integrations.gmail as gmail

service = gmail.create_gmail_client()
results = gmail.list_unread_messages(service, max_results=10)

unread_email = []

for msg in results.get("messages", []):
    msg_data = gmail.fetch_message(service, msg["id"])
    email_obj = gmail.parse_message(msg_data)
    current_email = {
        "sender": str(email_obj.get("From", "Unknown Sender")),
        "subject": str(email_obj.get("Subject", "No Subject")),
        "body": gmail.get_message_body(email_obj),
    }
    unread_email.append(current_email)

print(json.dumps(unread_email, indent=2, ensure_ascii=False))
