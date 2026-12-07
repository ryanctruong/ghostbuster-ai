import argparse

from google.cloud import pubsub_v1

import config
import db.mailbox_state as mailbox_state
import integrations.gmail as gmail

def resume(gmail_service, subscriber, service_url):
    subscription = subscriber.subscription_path(config.GOOGLE_CLOUD_PROJECT, "ghostbuster-gmail-push")
    current = subscriber.get_subscription(request={"subscription": subscription})
    if current.push_config.push_endpoint:
        raise RuntimeError("Pause push delivery before running this command.")

    profile = gmail_service.users().getProfile(userId="me").execute()
    email_address = profile["emailAddress"]
    with mailbox_state.lock_mailbox(email_address) as (connection, state):
        if state is None or state["last_history_id"] is None:
            raise RuntimeError("Initialize the mailbox with scripts.watch_gmail first.")

        profile = gmail_service.users().getProfile(userId="me").execute()
        mailbox_state.advance_history(connection, email_address, profile["historyId"])

    service_url = service_url.rstrip("/")
    subscriber.modify_push_config(request={
        "subscription": subscription,
        "push_config": {
            "push_endpoint": f"{service_url}/api/process-mail",
            "oidc_token": {
                "service_account_email": f"ghostbuster-push@{config.GOOGLE_CLOUD_PROJECT}.iam.gserviceaccount.com",
                "audience": service_url,
            },
        },
    })
    print("Resumed. Emails at or before history bookmark", profile["historyId"], "were skipped.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--service-url", required=True)
    args = parser.parse_args()
    with pubsub_v1.SubscriberClient() as subscriber:
        resume(gmail.init_service(), subscriber, args.service_url)
