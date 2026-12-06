from services.gmail_watch import watch_mailbox

if __name__ == "__main__":
    state = watch_mailbox()
    print(f"History bookmark: {state['last_history_id']}, Expiration: {state['watch_expires_at'].isoformat()}")
