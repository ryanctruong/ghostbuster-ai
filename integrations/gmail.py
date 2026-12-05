import base64
from email import policy
from email.parser import BytesParser

from bs4 import BeautifulSoup
import google.auth
from googleapiclient.discovery import build

def create_gmail_client():
    creds, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/gmail.readonly"]
    )
    return build("gmail", "v1", credentials=creds)

def list_unread_messages(service, max_results=10):
    return service.users().messages().list(
        userId="me",
        labelIds=["INBOX", "UNREAD"],
        maxResults=max_results
    ).execute()

def fetch_message(service, msg_id):
    return service.users().messages().get(
        userId="me", id=msg_id, format="raw"
    ).execute()

def get_message_body(email_obj):
    body_part = email_obj.get_body(preferencelist=("html", "plain"))

    if body_part:
        content = body_part.get_content()
        if body_part.get_content_type() == "text/html":
            soup = BeautifulSoup(content, "html.parser")
            for tag in soup(["style", "script", "head"]):
                tag.decompose()
            full_body = soup.get_text(separator="\n", strip=True)
        else:
            full_body = content
    else:
        full_body = ""

    return full_body

def parse_message(msg_data):
    raw_bytes = base64.urlsafe_b64decode(msg_data["raw"])
    return BytesParser(policy=policy.default).parsebytes(raw_bytes)