# ghostbuster-ai

## Daily Gmail watch renewal

`POST /api/renew-watch` calls `services/gmail_watch.watch_mailbox()` and saves the
watch expiration while preserving the existing processing bookmark. The local
command `python -m scripts.watch_gmail` uses the same implementation.

After deploying the endpoint, configure the GCP Cloud Scheduler HTTP job
`ghostbuster-renew-watch` in `us-central1` with schedule `0 8 * * *` and timezone
`America/Chicago`. Target the Cloud Run service URL plus `/api/renew-watch` using
POST and OIDC. The OIDC audience is the base service URL, without the route.
Use `ghostbuster-scheduler@rt-pweb-prod.iam.gserviceaccount.com` with Cloud Run
Invoker on this service. Cloud Run must continue to require authentication.

Set an attempt deadline of 600 seconds and retry temporary failures. The endpoint
returns HTTP 200 on success and 500 on failure. Run the job manually once after
creation and confirm its successful response and `watch_expires_at` in Neon.
Gmail sends a notification when the watch is renewed; this is expected. The
schedule is managed in GCP independently of the GitHub deployment workflow.
