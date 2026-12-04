from integrations.gmail import create_gmail_client, get_unread_messages

service = create_gmail_client()
results = get_unread_messages(service, max_results=10)

for msg in results.get("messages", []):
    msg_data = service.users().messages().get(
        userId="me", id=msg["id"], format="full"
    ).execute()
    
    headers = msg_data["payload"]["headers"]
    subject = next((h["value"] for h in headers if h["name"] == "Subject"), "No Subject")
    print(f"ID: {msg['id']} | Subject: {subject}")