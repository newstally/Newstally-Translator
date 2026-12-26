# NewsTally Translator

Open-source, CPU-first translation tooling for NewsTally, powered by the official distilled **AI4Bharat IndicTrans2** checkpoints. The repository contains a Python CLI, a public-example batch workflow, and the code for NewsTally's private Backblaze B2 translation gateway and queue runner. Private article text is handled only at runtime and is never committed to this public repository.

> **Public-repository warning:** files committed here, workflow logs, and workflow artifacts may be visible to the public. Only place text in `examples/` or `data/public/` that you are allowed to publish. Do not put confidential, embargoed, private, personal, or customer data in this repo.

## What it supports

- English → supported Indic languages; supported Indic languages → English; and Indic → Indic.
- Official IndicTrans2 language-script codes, including alternate scripts published for Kashmiri, Manipuri, and Sindhi.
- CPU inference by default; CUDA is selected automatically when available.
- JSON Lines batch input/output with stable record IDs.
- Conservative paragraph/sentence chunking; input is not silently truncated.
- Lazy loading: only the checkpoint needed for the requested direction is loaded into a process.
- Pinned immutable Hugging Face revisions; model weights are downloaded at runtime and are not stored in Git.

## Models and attribution

| Translation route | Distilled checkpoint |
|---|---|
| English → Indic | [indictrans2-en-indic-dist-200M](https://huggingface.co/ai4bharat/indictrans2-en-indic-dist-200M) |
| Indic → English | [indictrans2-indic-en-dist-200M](https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M) |
| Indic → Indic | [indictrans2-indic-indic-dist-320M](https://huggingface.co/ai4bharat/indictrans2-indic-indic-dist-320M) |

AI4Bharat's release documentation lists these model checkpoints under the MIT License. Different upstream corpora have separate terms; this project does not bundle training or evaluation datasets. The separate [IndicTransToolkit](https://github.com/VarunGumma/IndicTransToolkit) dependency is also MIT-licensed. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [MODEL_PROVENANCE.md](MODEL_PROVENANCE.md). Licenses do not guarantee immunity from every possible legal claim.

## Quick start (local CPU)

Python 3.10+ is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.5.1,<3"
python -m pip install -r requirements-inference-cpu.txt
python -m pip install --no-deps .
```

The first inference downloads the selected checkpoint from Hugging Face (roughly 0.8–1.3 GB depending on route). The model pages currently require the operator to sign in and accept their access conditions. After acceptance, set `HF_TOKEN` locally if a read token is required:

```bash
export HF_TOKEN="hf_your_read_token"
```

Never commit this token.

Translate one text string:

```bash
nt-translator text --source eng --target hin --text "India is a diverse country with many languages."
```

List supported language aliases:

```bash
nt-translator languages
```

## Batch format

Input is JSONL (one JSON object per line), with a stable `id` and string `text` field:

```json
{"id":"article-001","text":"A public article paragraph goes here."}
{"id":"article-002","text":"Another public text goes here."}
```

Run a batch:

```bash
nt-translator batch --input examples/sample-input.jsonl --output artifacts/translated.jsonl --source eng --target hin --batch-size 2
```

Each output record preserves the input `id` and contains `source_language`, `target_language`, `translated_text`, `model_id`, and `model_revision`.

## Free GitHub Actions workflow

- **CI** installs lightweight test dependencies and runs unit tests; it does not download model weights.
- **Translate public batch with IndicTrans2** is manually triggered and runs a CPU-only batch from a JSONL file already committed under `examples/` or `data/public/`. The result is a short-retention Actions artifact.

Standard GitHub-hosted runner usage is free for public repositories under GitHub's published policy, but limits and terms can change. Actions is a batch runner, not a continuously available translation API/server. Jobs have startup time and finite timeouts; model downloads can be large and CPU translation can be slow for large corpora.

To run the workflow:

1. Review and accept the access conditions for all three model pages above on your own Hugging Face account.
2. Create a read-only Hugging Face token and add it in **Settings → Secrets and variables → Actions** as `HF_TOKEN`.
3. Commit a public JSONL file under `examples/` or `data/public/`.
4. Open **Actions → Translate public batch with IndicTrans2 → Run workflow**.
5. Choose the input file and source/target aliases, then download the artifact.

The repository is public, so workflow inputs, logs and uploaded artifacts must be treated as public. Do not process private drafts, customer data, or unpublished articles through this workflow.

## Language aliases

| Alias | IndicTrans2 ID | Language / script |
|---|---|---|
| asm | asm_Beng | Assamese |
| ben | ben_Beng | Bengali |
| brx | brx_Deva | Bodo |
| doi | doi_Deva | Dogri |
| eng | eng_Latn | English |
| kas-arab | kas_Arab | Kashmiri (Arabic) |
| kas-deva | kas_Deva | Kashmiri (Devanagari) |
| pan | pan_Guru | Punjabi |
| san | san_Deva | Sanskrit |
| mai | mai_Deva | Maithili |
| mal | mal_Mlym | Malayalam |
| sat | sat_Olck | Santali |
| snd-arab | snd_Arab | Sindhi (Arabic) |
| snd-deva | snd_Deva | Sindhi (Devanagari) |
| mar | mar_Deva | Marathi |
| mni-beng | mni_Beng | Manipuri (Bengali) |
| tam | tam_Taml | Tamil |
| mni-mtei | mni_Mtei | Manipuri (Meitei) |
| tel | tel_Telu | Telugu |
| gom | gom_Deva | Konkani |
| guj | guj_Gujr | Gujarati |
| hin | hin_Deva | Hindi |
| npi | npi_Deva | Nepali |
| urd | urd_Arab | Urdu |
| kan | kan_Knda | Kannada |
| ory | ory_Orya | Odia |

This CLI includes the 22 scheduled languages and additional official script IDs where upstream publishes variants. Language detection is not automatic.

**Upstream model note:** AI4Bharat's IndicTrans2 model cards point readers to its newer Indic-Translate release and recommend evaluating it. This project intentionally remains on IndicTrans2 as requested; it does not silently substitute another model family.

## Project boundaries (initial release)

- The private gateway uses a Cloudflare Worker + D1 only for authenticated ingestion and small queue metadata; article text and translations are stored in private Backblaze B2, not R2.
- The public Worker read endpoint serves completed translations only; there is no anonymous public ingest or inference endpoint.
- No NewsTally article crawler or external-site content database is included.
- No model weights, training corpora, evaluation corpora, or private news content committed to Git.
- The private queue workflow currently defaults to English → Hindi to validate the end-to-end path with a small compute budget; additional target languages can be enabled explicitly.
- No model fine-tuning or training job; this repository runs inference only.

Machine translation can mistranslate names, numbers, quotations, legal terms, political statements and context. A fluent editor must review translated news before publication. The model does not establish truth, grant rights to source text or replace fact-checking.

## Development

```bash
python -m pip install --upgrade pip pytest
python -m pip install --no-deps -e .
python -m pytest
```

## License

The NewsTally wrapper code is MIT-licensed; see [LICENSE](LICENSE). Upstream checkpoints and dependencies retain their own separate notices.
