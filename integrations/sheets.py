import google.auth
from googleapiclient.discovery import build

import config

def init_service():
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

def update_dropdown(service, row_num, dropdown_value):
    service.spreadsheets().values().update(
        spreadsheetId=config.SPREADSHEET_ID,
        range=f"Sheet1!D{row_num}",
        valueInputOption="RAW",
        body={"values": [[dropdown_value]]},
    ).execute()