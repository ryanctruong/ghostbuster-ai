from google.cloud import pubsub_v1
from google.api_core.exceptions import DeadlineExceeded

import config
import db.mailbox_state as mailbox_state
import integrations.gmail as gmail

from main import process_email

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

def handle_notification(subscriber, subscription, received, gmail_service, email_address):
    try:
        process_mailbox(gmail_service, email_address)
    except mailbox_state.MailboxBusyError:
        print("Mailbox busy; continuing to listen for notifications.", flush=True)
        return
    except Exception as error:
        print(
            f"Processing failed ({type(error).__name__}); notification left "
            "unacknowledged. Bookmark unchanged unless already committed.",
            flush=True,
        )
        return
    subscriber.acknowledge(request={
        "subscription": subscription,
        "ack_ids": [received.ack_id],
    })

def main():
    gmail_service = gmail.init_service()
    email_address = gmail_service.users().getProfile(userId="me").execute()["emailAddress"]

   # catch up on emails
    try:
        process_mailbox(gmail_service, email_address)
    except mailbox_state.MailboxBusyError:
        print("Mailbox busy; continuing to listen for notifications.", flush=True)

    # listen for new notifications
    with pubsub_v1.SubscriberClient() as subscriber:
        subscription = subscriber.subscription_path(config.GOOGLE_CLOUD_PROJECT, config.GOOGLE_SUBSCRIPTION,)
        print(f"Listening on {subscription}.", flush=True)

        while True:
            try:
                response = subscriber.pull(request={"subscription": subscription, "max_messages": 10}, timeout=30,)
            except DeadlineExceeded:
                continue
            for received in response.received_messages:
                handle_notification(subscriber, subscription, received, gmail_service, email_address)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Listener stopped.")
