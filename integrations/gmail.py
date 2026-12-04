import google.auth
from googleapiclient.discovery import build

def create_gmail_client():
    creds, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/gmail.readonly"]
    )
    return build("gmail", "v1", credentials=creds)

def get_unread_messages(service, max_results=10):
    return service.users().messages().list(
        userId="me",
        labelIds=["INBOX", "UNREAD"],
        maxResults=max_results
    ).execute()
