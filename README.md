# Ghostbuster AI: Automated Job Application Tracking

Ghostbuster AI monitors Gmail for job application updates, uses Gemini to classify their application status, and matches actionable emails to companies in a Google Sheets tracker. Relevant emails update the tracker and are marked as read after a successful spreadsheet update. Neon Postgres stores processing progress, model results, and prediction metadata—including email inputs, company candidates, model IDs, and prompt hashes—so decisions can be reviewed and interrupted work can resume without repeating completed steps.

Gmail notifications flow through GCP Pub/Sub to a Cloud Run service that processes new emails automatically.

## Tech Stack

- **Python** — application and processing logic.
- **Flask and Gunicorn** — HTTP endpoints and application server.
- **Gmail API and Google OAuth** — mailbox notifications, email access, and marking messages as read.
- **Google Sheets API** — company lookup and application status updates.
- **Gemini through Vertex AI** — company matching and email classification.
- **GCP Pub/Sub** — authenticated delivery of Gmail notifications.
- **GCP Cloud Run** — container hosting for processing and watch renewal endpoints.
- **GCP Cloud Scheduler** — daily Gmail watch renewal.
- **GCP Secret Manager** — OAuth credential and database connection storage.
- **GCP Artifact Registry** — Docker image storage.
- **GCP IAM and Workload Identity Federation** — runtime permissions and GitHub deployment authentication.
- **Neon Postgres and Psycopg** — mailbox bookmarks, processing locks, and per-email results.
- **Pydantic** — structured LLM responses and validation.
- **Docker and GitHub Actions** — container builds and deployment after PR merges into `main`.

## Repository Folders

- **`db/`** — database connections and helpers for mailbox state and email processing records.
- **`db/migrations/`** — SQL migrations defining the application's Postgres schema.
- **`integrations/`** — Gmail, Gemini, and Google Sheets API clients and helper functions.
- **`resources/`** — application resources used during email processing.
- **`resources/prompts/`** — system prompts for company matching and application status classification.
- **`scripts/`** — local tools for listening to notifications, registering watches, and resuming delivery while skipping pending emails.
- **`services/`** — company matching, classification, email processing, mailbox coordination, and Gmail watch renewal logic.
- **`utils/`** — shared utilities such as loading prompt files and building prediction metadata.

The root `app.py` exposes the HTTP endpoints, `config.py` holds application configuration, and `Dockerfile` defines the Cloud Run container.

## Application Workflow

Gmail notifications signal mailbox changes; the application discovers message IDs from the last saved history bookmark. Emails from blocked sender addresses bypass company matching and classification, avoiding both Gemini calls. Their sender address is saved in the database's `skip` field, and processing is marked completed. Completed emails are skipped, and saved model results are reused on retries. The bookmark advances only after the entire discovered batch succeeds.

```mermaid
flowchart TD
    Gmail[New Gmail inbox message] --> Topic[GCP Pub/Sub topic]
    Topic --> Push[Authenticated push subscription]
    Push --> Run[Cloud Run processing endpoint]
    Run --> Lock[Lock mailbox and read Neon history bookmark]
    Lock --> Discover[Discover new message IDs through Gmail history]
    Discover --> Batch[Process each discovered email]
    Batch --> Done{Already completed?}
    Done -->|Yes| Next[Continue to next email]
    Done -->|No| Checkpoint{Spreadsheet already updated?}
    Checkpoint -->|Yes| Read
    Checkpoint -->|No| Fetch[Fetch email and parse sender]
    Fetch --> Blocked{Sender in EMAIL_BLOCKLIST?}
    Blocked -->|Yes| Skip[Save sender in skip and mark completed in Neon]
    Skip --> Next
    Blocked -->|No| Body[Extract email body]
    Body --> Classify[Classify email using Gemini or saved result]
    Classify --> Relevant{Valid status update?}
    Relevant -->|No| Complete[Save completion in Neon]
    Relevant -->|Yes| Match[Match company using Gemini or saved result]
    Sheets[Google Sheets company list] -.-> Match
    Match --> Matched{Company matched?}
    Matched -->|No| Complete
    Matched -->|Yes| Update[Update Google Sheets and save progress]
    Update --> Read[Mark email as read]
    Read --> Complete
    Complete --> Next
    Next --> Finished[After all emails succeed: advance bookmark and release lock]
    Finished --> Ack[Return HTTP success to acknowledge notification]
    Run -.->|Processing failure| Retry[Return error so Pub/Sub retries]
    Retry -.-> Push

    Scheduler[Cloud Scheduler: daily] --> Renewal[Cloud Run watch renewal endpoint]
    Renewal --> Watch[Renew Gmail watch]
    Watch --> Expiration[Save expiration in Neon and preserve bookmark]
    Watch -.->|Registration notification| Topic
```

Blocked emails keep their existing read/unread state. Emails without a company match or a relevant status remain unread. Actionable emails without a company match retain their classification and match result in Neon, but are not added to a review sheet. Previously completed unmatched emails are not automatically reprocessed. Processing results and the spreadsheet update checkpoint allow retries to resume unfinished steps, including emails partially processed under the previous matching-first workflow.
