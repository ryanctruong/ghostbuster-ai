import db.mailbox_state as mailbox_state
from services.email_processor import process_email

def discover_new_messages(gmail_service, start_history_id):
    page_token = None
    message_ids = {}

    while True:
        response = gmail_service.users().history().list(
            userId="me",
            startHistoryId=str(start_history_id),
            historyTypes=["messageAdded"],
            pageToken=page_token,
        ).execute()
        for record in response.get("history", []):
            for added in record.get("messagesAdded", []):
                message = added["message"]
                message_id = message["id"]
                if "INBOX" in message.get("labelIds", []):
                    message_ids[message_id] = None
        page_token = response.get("nextPageToken")

        if not page_token:
            return list(message_ids), str(response["historyId"])

def process_mailbox(gmail_service, email_address):
    with mailbox_state.lock_mailbox(email_address) as (connection, state):
        message_ids, latest_history_id = discover_new_messages(gmail_service, state["last_history_id"])

        for message_id in message_ids:
            process_email(message_id)

        mailbox_state.advance_history(connection, email_address, latest_history_id)
    print(f"Mailbox caught up: {len(message_ids)} message(s) checked.", flush=True)

