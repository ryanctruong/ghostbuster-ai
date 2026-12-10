import os
from dotenv import load_dotenv
from google.genai import types

from services.email_blocklist import parse_blocklist

load_dotenv()

GOOGLE_CLOUD_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT")
GOOGLE_CLOUD_LOCATION=os.getenv("GOOGLE_CLOUD_LOCATION")

GOOGLE_TOPIC="ghostbuster-gmail"
GOOGLE_SUBSCRIPTION="ghostbuster-gmail-test"

SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
GMAIL_CREDENTIALS_FILE = os.getenv("GMAIL_CREDENTIALS_FILE")
GMAIL_ACCOUNT_EMAIL = os.getenv("GMAIL_ACCOUNT_EMAIL")
EMAIL_BLOCKLIST = parse_blocklist(os.getenv("EMAIL_BLOCKLIST"))

MODEL="gemini-3.8-flash"
SAFETY_SETTINGS = [
    types.SafetySetting(
        category=category,
        threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
    )
    for category in (
        types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
        types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
        types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
        types.HarmCategory.HARM_CATEGORY_HARASSMENT,
    )
]

DATABASE_URL = os.getenv("DATABASE_URL")
