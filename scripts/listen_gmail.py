from google.cloud import pubsub_v1
from google.api_core.exceptions import DeadlineExceeded

import config
import db.mailbox_state as mailbox_state
import integrations.gmail as gmail

import services.mailbox_processor as mailbox_processor

def handle_notification(subscriber, subscription, received, gmail_service, email_address):
    try:
        mailbox_processor.process_mailbox(gmail_service, email_address)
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

    # Catch up on emails.
    try:
        mailbox_processor.process_mailbox(gmail_service, email_address)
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
