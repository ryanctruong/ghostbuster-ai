from email.utils import parseaddr

import db.email_processing as processing
import integrations.gmail as gmail
import integrations.gemini as gemini
import integrations.sheets as sheet
import services.classifier as classifier
import services.email_blocklist as email_blocklist
import services.matcher as matcher
import utils.prediction_metadata as prediction_metadata
import config

MODEL_CLIENT = gemini.init_client()
SHEET_SERVICE = sheet.init_service()
GMAIL_SERVICE = gmail.init_service()

def process_email(message_id):
    email_address = GMAIL_SERVICE.users().getProfile(userId="me").execute()["emailAddress"]
    record = processing.get_or_create(email_address, message_id)
    if record["status"] == "completed":
        print(f"Email {message_id} already completed; skipping.")
        return record

    if record["sheet_updated_at"] is not None:
        gmail.mark_as_read(GMAIL_SERVICE, message_id)
        return processing.mark_completed(email_address, message_id)

    msg_data = gmail.fetch_message(GMAIL_SERVICE, message_id)
    email_obj = gmail.parse_message(msg_data)

    sender = str(email_obj.get("From", "Unknown Sender"))
    if email_blocklist.is_blocked_sender(
        sender, config.EMAIL_BLOCKLIST
    ):
        print(f"Email {message_id} is from a blocked sender; skipping.")
        return processing.mark_skipped(
            email_address, message_id, parseaddr(sender)[1].casefold()
        )

    email_metadata = {
        "sender": sender,
        "subject": str(email_obj.get("Subject", "No Subject")),
        "body": gmail.get_message_body(email_obj),
    }

    email_metadata = (record.get("metadata") or {}).get("email", email_metadata)

    if record["match_result"] is None:
        rows = sheet.get_sheet_values(SHEET_SERVICE)
        companies = [
            {"row_number": row_number, "company_name": row[0].strip()}
            for row_number, row in enumerate(rows[1:], start=2)
            if row and row[0].strip() and (
                len(row) < 4 or row[3].strip().casefold() != "rejected"
            )
        ]
        match = matcher.match_company(MODEL_CLIENT, email_metadata, companies)
        metadata = prediction_metadata.build_metadata(
            email_metadata,
            stage="matching",
            model=config.MODEL,
            prompt=matcher.SYSTEM_INSTRUCTION,
            spreadsheet_id=config.SPREADSHEET_ID,
            candidates=companies,
        )
        record = processing.save_match(
            email_address, message_id, match.model_dump(mode="json"), metadata
        )

    match = record["match_result"]

    if match["row_number"] is None:
        print("No matching company found.")
        return processing.mark_completed(email_address, message_id)

    if record["classification_result"] is None:
        email_metadata = (record.get("metadata") or {}).get("email", email_metadata)
        classification = classifier.classify_email(MODEL_CLIENT, email_metadata)
        metadata = prediction_metadata.build_metadata(
            email_metadata,
            stage="classification",
            model=config.MODEL,
            prompt=classifier.SYSTEM_INSTRUCTION,
        )
        record = processing.save_classification(
            email_address, message_id, classification.model_dump(mode="json"), metadata
        )

    classification = record["classification_result"]["classification"]

    if classification == "N/A":
        print("No valid classification found.")
        return processing.mark_completed(email_address, message_id)

    sheet.update_dropdown(SHEET_SERVICE, match["row_number"], classification)
    processing.mark_sheet_updated(email_address, message_id)
    gmail.mark_as_read(GMAIL_SERVICE, message_id)
    return processing.mark_completed(email_address, message_id)
