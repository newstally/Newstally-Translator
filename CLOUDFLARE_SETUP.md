# Cloudflare secrets for NewsTally translation

This file documents the secret slots to create after the translation gateway Worker is deployed.
Cloudflare does not support empty Worker secret values, so these names cannot be pre-created as usable secrets.
Do not create fake/placeholder secret values. Add the real values in **Workers & Pages → newstally-translation-gateway → Settings → Variables and Secrets → Add → Secret**.

## Required Worker secrets (user supplies values)

| Secret name | Value |
|---|---|
| `B2_KEY_ID` | Backblaze Application Key ID for the restricted `newstally-storage` bucket key |
| `B2_APPLICATION_KEY` | Backblaze Application Key secret |
| `TRANSLATION_INGEST_TOKEN` | A new random 32+ byte token used only between the private GitHub Actions runner and the gateway |

## Non-secret Worker variables (can be configured in Wrangler)

| Variable | Value |
|---|---|
| `B2_BUCKET_NAME` | `newstally-storage` |
| `B2_BUCKET_ID` | `b75ed2777890a0d6ac2f0b14` |
| `B2_ENDPOINT` | `https://s3.us-west-004.backblazeb2.com` |
| `B2_REGION` | `us-west-004` |
| `B2_PREFIX` | `translations/` |
| `TRANSLATION_WINDOW_HOURS` | `2` |

## Hugging Face

If the chosen IndicTrans2 model needs authenticated downloads, add `HF_TOKEN` as a **GitHub Actions repository secret** in `newstally/Newstally-Translator`. It is not a Backblaze or Cloudflare credential.

## Important

- Never paste any key/token into a public issue, commit, workflow log, or chat.
- Never use the Backblaze master key. Use a restricted key for this bucket and prefix.
- The gateway must be deployed before adding its Worker secrets. Empty secret bindings are not supported.
- The queue must only enqueue articles on successful first sync and enforce `saved_at_ms >= now - 2 hours`; it must not scan the old archive.
- The website and Android app must access translations through a controlled read endpoint/cache, never with B2 credentials or a public bucket.
