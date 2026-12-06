import json

import integrations.gmail as gmail
import integrations.gemini as gemini
import integrations.sheets as sheet
import services.classifier as classifier
import services.matcher as matcher

MODEL_CLIENT = gemini.init_client()
SHEET_SERVICE = sheet.init_service()
GMAIL_SERVICE = gmail.init_service()

def process_email(message_id):
    rows = sheet.get_sheet_values(SHEET_SERVICE)

    companies = [
        {"row_number": row_number, "company_name": row[0].strip(), }
        for row_number, row in enumerate(rows[1:], start=2)
        if row and row[0].strip() and (
            len(row) < 4 or row[3].strip().casefold() != "rejected"
        )
    ]

    msg_data = gmail.fetch_message(GMAIL_SERVICE, message_id)
    email_obj = gmail.parse_message(msg_data)

    email_metadata = {
        "sender": str(email_obj.get("From", "Unknown Sender")),
        "subject": str(email_obj.get("Subject", "No Subject")),
        "body": gmail.get_message_body(email_obj),
    }

    match = matcher.match_company(MODEL_CLIENT, email_metadata, companies)
    if match.row_number is None:
        print("No matching company found.")
        return

    classification = classifier.classify_email(MODEL_CLIENT, email_metadata)

    if classification.classification == "N/A":
        print("No valid classification found.")
        return

    sheet.update_dropdown(SHEET_SERVICE, match.row_number, classification.classification)