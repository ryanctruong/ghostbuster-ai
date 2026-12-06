import base64
from email import policy
from email.parser import BytesParser

from bs4 import BeautifulSoup
import google.auth
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

import config

def init_service():
    scopes = ["https://www.googleapis.com/auth/gmail.modify"]
    if config.GMAIL_CREDENTIALS_FILE:
        creds = Credentials.from_authorized_user_file(
            config.GMAIL_CREDENTIALS_FILE, scopes=scopes
        )
    else:
        creds, _ = google.auth.default(scopes=scopes)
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

def mark_as_read(service, msg_id):
    return service.users().messages().modify(
        userId="me", id=msg_id, body={"removeLabelIds": ["UNREAD"]}
    ).execute()

def _is_hidden_element(tag):
    if tag.has_attr("hidden"):
        return True

    styles = {}
    for declaration in tag.get("style", "").split(";"):
        property_name, separator, value = declaration.partition(":")
        if separator:
            styles[property_name.strip().lower()] = (
                value.split("!", 1)[0].strip().lower()
            )

    if styles.get("display") == "none": return True
    if styles.get("visibility") in {"hidden", "collapse"}: return True

    try:
        return float(styles.get("opacity", "1")) == 0
    except ValueError:
        return False

def get_message_body(email_obj):
    body_part = email_obj.get_body(preferencelist=("html", "plain"))

    if body_part:
        content = body_part.get_content()
        if body_part.get_content_type() == "text/html":
            soup = BeautifulSoup(content, "html.parser")
            for tag in soup(["style", "script", "head", "template", "noscript"]):
                tag.decompose()
            for tag in soup.find_all(_is_hidden_element):
                if tag.parent is not None:
                    tag.decompose()
            text = soup.get_text(separator="\n", strip=True)
            full_body = "\n".join(line.strip() for line in text.splitlines() if line.strip())
        else:
            full_body = content
    else:
        full_body = ""

    return full_body

def parse_message(msg_data):
    raw_bytes = base64.urlsafe_b64decode(msg_data["raw"])
    return BytesParser(policy=policy.default).parsebytes(raw_bytes)
