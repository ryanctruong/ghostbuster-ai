import google.auth
from googleapiclient.discovery import build

credentials, _ = google.auth.default(
    scopes=["https://www.googleapis.com/auth/gmail.readonly"]
)
gmail = build("gmail", "v1", credentials=credentials)

response = gmail.users().watch(
    userId="me",
    body={
        "topicName": "projects/rt-pweb-prod/topics/ghostbuster-gmail",
        "labelIds": ["INBOX"],
        "labelFilterBehavior": "INCLUDE",
    },
).execute()

print(response)