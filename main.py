import json

import integrations.gmail as gmail
import integrations.gemini as gemini
import integrations.sheets as sheet
import services.classifier as classifier
import services.matcher as matcher

MODEL_CLIENT = gemini.init_client()
SHEET_SERVICE = sheet.init_service()
GMAIL_SERVICE = gmail.init_service()

RESULTS = gmail.list_unread_messages(GMAIL_SERVICE, max_results=10)
ROWS = sheet.get_sheet_values(SHEET_SERVICE)

COMPANIES = [
    {"row_number": row_number, "company_name": row[0].strip(), }
    for row_number, row in enumerate(ROWS[1:], start=2)
    if row and row[0].strip() and (
        len(row) < 4 or row[3].strip().casefold() != "rejected"
    )
]

for msg in RESULTS.get("messages", []):
    msg_data = gmail.fetch_message(GMAIL_SERVICE, msg["id"])
    email_obj = gmail.parse_message(msg_data)

    email_metadata = {
        "sender": str(email_obj.get("From", "Unknown Sender")),
        "subject": str(email_obj.get("Subject", "No Subject")),
        "body": gmail.get_message_body(email_obj),
    }

    check_company = matcher.match_company(MODEL_CLIENT, email_metadata, COMPANIES)

    print(check_company.model_dump())

    if check_company.row_number is not None:
        email_classification = classifier.classify_email(MODEL_CLIENT, email_metadata)
        print(email_classification.model_dump())

        if email_classification.classification != "N/A":
            try:
                sheet.update_dropdown(SHEET_SERVICE, check_company.row_number, email_classification.classification)
                print(f"Updated dropdown for row {check_company.row_number} with value {email_classification.classification}")
            except Exception as e:
                print(f"Failed to update dropdown: {e}")
        else:
            print("No valid classification to update.")
    else:
        print("No matching company found.")