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

def update_dropdown(service, rows, search_value, dropdown_value):
    for row_number, row in enumerate(rows[1:], start=2):
        if row and row[0] == search_value:
            service.spreadsheets().values().update(
                spreadsheetId=config.SPREADSHEET_ID,
                range=f"Sheet1!D{row_number}",
                valueInputOption="RAW",
                body={"values": [[dropdown_value]]},
            ).execute()
            return row_number

    return None 