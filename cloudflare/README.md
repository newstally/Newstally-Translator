# Private NewsTally translation gateway

This service is separate from the public examples workflow. It accepts only newly published NewsTally articles (maximum age: two hours), stores source and translated JSON objects in a private Backblaze B2 bucket, and keeps only small queue/index metadata in Cloudflare D1.

## Private data boundary

- Article text is sent to the gateway over HTTPS and stored in the private B2 bucket under `translations/incoming/`.
- GitHub Actions fetches one eligible job into the runner's temporary directory, performs CPU inference, and posts the result back.
- Private article text is never committed, uploaded as an Actions artifact, printed to logs, or cached by this workflow.
- The public manual `translate-batch.yml` remains restricted to public JSONL files under `examples/` or `data/public/`.
- Jobs are rejected if the publication timestamp is older than two hours or more than five minutes in the future.

## Required secrets and variables

GitHub Actions secrets: `HF_TOKEN`, `TRANSLATION_INGEST_TOKEN`.

Cloudflare Worker bindings: `DB`, `B2_KEY_ID`, `B2_APPLICATION_KEY`, `TRANSLATION_INGEST_TOKEN`, `B2_BUCKET_ID`, `B2_BUCKET_NAME`, `B2_ENDPOINT`, `B2_REGION`, `B2_PREFIX`, and optional `DEFAULT_TARGET_LANGUAGES` (defaults to `hin`).

## API

- `POST /v1/ingest` — authenticated; body fields: `article_id`, `title`, `summary`, `body`, `source_language`, `target_languages`, `published_at_ms`.
- `GET /internal/claim` — authenticated; claims one recent job.
- `POST /internal/complete` — authenticated; saves the translation.
- `POST /internal/fail` — authenticated; records a retryable failure.
- `GET /v1/articles/{firestoreArticleId}?lang=hin` — public read endpoint for published translations.
- `GET /health` — reports whether required bindings exist.

Target language aliases follow `src/newstally_translator/languages.py`. Default is Hindi (`hin`) to keep the first production queue small; the endpoint accepts multiple languages for each article when the caller supplies them.

## Site integration

A trusted server-side publisher must call `POST /v1/ingest` after a successful Firestore write. Do not call it directly from browser JavaScript because that would expose the ingestion token. Configure a server-side Netlify function with the gateway URL and token, and have the authenticated NewsTally admin publishing flow invoke that function with the new Firestore article ID and exact saved article body.

The Android app consumes the same public read endpoint as the website. No separate Android translation storage is required.
