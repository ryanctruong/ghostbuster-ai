import integrations.gmail as gmail
import db.mailbox_state as mailbox_state

import config

def watch_mailbox():
    GMAIL_SERVICE = gmail.init_service()
    profile = GMAIL_SERVICE.users().getProfile(userId="me").execute()
    response = GMAIL_SERVICE.users().watch(
        userId="me",
        body={
            "topicName": f"projects/{config.GOOGLE_CLOUD_PROJECT}/topics/{config.GOOGLE_TOPIC}",
            "labelIds": ["INBOX"],
            "labelFilterBehavior": "INCLUDE",
        },
    ).execute()

    return mailbox_state.save_watch( profile["emailAddress"], response["historyId"], response["expiration"] )

if __name__ == "__main__":
    state = watch_mailbox()
    print(f"History bookmark: {state['last_history_id']}, Expiration: {state['watch_expires_at'].isoformat()}")
