#!/usr/bin/env python3
"""Process one private translation job without persisting article text in GitHub."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def request_json(url: str, token: str, method: str = "GET", payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        # Never print the response body: it may contain article text.
        raise RuntimeError(f"gateway_http_{exc.code}") from None


def main() -> int:
    base = os.environ["TRANSLATION_GATEWAY_URL"].rstrip("/")
    token = os.environ["TRANSLATION_INGEST_TOKEN"]
    claimed = request_json(base + "/internal/claim", token)
    job = claimed.get("job")
    if not job:
        print("No eligible article translation jobs.")
        return 0

    job_id = str(job["job_id"])
    source = str(job["source_lang"])
    target = str(job["target_lang"])
    text = str(job["text"])
    try:
        with tempfile.TemporaryDirectory(prefix="nt-translation-") as tmp:
            input_path = Path(tmp) / "input.jsonl"
            output_path = Path(tmp) / "output.jsonl"
            input_path.write_text(
                json.dumps({"id": job_id, "text": text}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    "nt-translator", "batch", "--input", str(input_path),
                    "--output", str(output_path), "--source", source,
                    "--target", target, "--batch-size", "1",
                ],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False,
            )
            if result.returncode != 0 or not output_path.is_file():
                raise RuntimeError("model_inference_failed")
            translated = json.loads(output_path.read_text(encoding="utf-8").splitlines()[0])
            translated_text = str(translated.get("translated_text", "")).strip()
            if not translated_text:
                raise RuntimeError("empty_translation")
            request_json(
                base + "/internal/complete", token, "POST",
                {
                    "job_id": job_id,
                    "translated_text": translated_text,
                    "model_id": translated.get("model_id", "ai4bharat/indictrans2"),
                    "model_revision": translated.get("model_revision", ""),
                },
            )
        print("Translation stored in private Backblaze B2.")
        return 0
    except Exception as exc:
        code = str(exc)[:80] if str(exc) else "translation_failed"
        try:
            request_json(base + "/internal/fail", token, "POST", {"job_id": job_id, "error_code": code})
        except Exception:
            pass
        print("Translation job failed; no article content was written to workflow logs.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
