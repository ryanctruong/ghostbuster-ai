import google.auth
from googleapiclient.discovery import build

import config

def create_spreadsheet_client():
    creds, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )

    return build("sheets", "v4", credentials=creds)

def get_sheet_values(service):
    result = service.spreadsheets().values().get(
        spreadsheetId=config.SPREADSHEET_ID,
        range="Sheet1"
    ).execute()
    return result.get("values", [])