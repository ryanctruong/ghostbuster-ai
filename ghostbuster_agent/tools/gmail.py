import google.auth
from googleapiclient.discovery import build

credentials, _ = google.auth.default(
    scopes=["https://www.googleapis.com/auth/gmail.readonly"]
)
gmail = build("gmail", "v1", credentials=credentials)

result = gmail.users().messages().list(
    userId="me",
    labelIds=["INBOX"],
    maxResults=1,
).execute()

def get_recent_emails():
    for item in result.get("messages", []):
        message = gmail.users().messages().get(
            userId="me",
            id=item["id"],
            format="full",
        ).execute()
        print(message.get("snippet", ""))

    if not result.get("messages"):
        print("Connected successfully; inbox is empty.")