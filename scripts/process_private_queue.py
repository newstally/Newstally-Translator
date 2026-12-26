#!/usr/bin/env python3
"""Claim/process one private translation job without exposing article text in logs."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path


def request_json(url: str, token: str, method: str = "GET", payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "NewsTally-Translator/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"gateway_http_{exc.code}") from None


def write_output(name: str, value: str) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as handle:
            handle.write(f"{name}={value}\n")


def claim_job(destination: Path) -> int:
    base = os.environ["TRANSLATION_GATEWAY_URL"].rstrip("/")
    token = os.environ["TRANSLATION_INGEST_TOKEN"]
    result = request_json(base + "/internal/claim", token)
    job = result.get("job")
    if not job:
        write_output("has_job", "false")
        print("No eligible translation jobs.")
        return 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    write_output("has_job", "true")
    print("Claimed one eligible translation job.")
    return 0


def process_job(job_path: Path) -> int:
    base = os.environ["TRANSLATION_GATEWAY_URL"].rstrip("/")
    token = os.environ["TRANSLATION_INGEST_TOKEN"]
    job = json.loads(job_path.read_text(encoding="utf-8"))
    job_id = str(job["job_id"])
    source = str(job["source_lang"])
    target = str(job["target_lang"])
    source_record = job.get("source") or {}
    source_fields = {key: str(source_record.get(key) or "") for key in ("title", "summary", "body")}

    try:
        if not source_fields["body"].strip():
            raise RuntimeError("empty_source_article")
        with tempfile.TemporaryDirectory(prefix="nt-translation-") as tmp:
            input_path = Path(tmp) / "input.jsonl"
            output_path = Path(tmp) / "output.jsonl"
            input_path.write_text(
                "".join(json.dumps({"id": field, "text": value}, ensure_ascii=False) + "\n"
                        for field, value in source_fields.items() if value.strip()),
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    "nt-translator", "batch", "--input", str(input_path),
                    "--output", str(output_path), "--source", source,
                    "--target", target, "--batch-size", "3",
                ],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False,
            )
            if result.returncode != 0:
                diagnostic = (result.stderr or "").lower()
                if "gated" in diagnostic or "401 client error" in diagnostic or "403 client error" in diagnostic:
                    raise RuntimeError("model_access_denied_check_huggingface_model_terms_and_read_token")
                if "revision" in diagnostic or "404 client error" in diagnostic:
                    raise RuntimeError("model_revision_or_repository_unavailable")
                if "out of memory" in diagnostic or "killed" in diagnostic:
                    raise RuntimeError("runner_memory_limit_exceeded")
                if "connection" in diagnostic or "timeout" in diagnostic or "temporarily unavailable" in diagnostic:
                    raise RuntimeError("model_download_network_error")
                if "numpy" in diagnostic and ("_array_api" in diagnostic or "not available" in diagnostic or "multiarray" in diagnostic):
                    raise RuntimeError("model_numpy_compatibility_error")
                if "sentencepiece" in diagnostic:
                    raise RuntimeError("model_sentencepiece_dependency_error")
                if "protobuf" in diagnostic:
                    raise RuntimeError("model_protobuf_compatibility_error")
                # Log only safe traceback structure and explicitly allowlisted identifiers.
                # Never log exception messages, source text, or unrestricted stderr.
                import re
                stderr_text = result.stderr or ""
                exception_types = re.findall(r"(?m)^([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)):", stderr_text)
                safe_type = exception_types[-1] if exception_types else "Unknown"
                frames = re.findall(r'File "[^"]*/([^/"]+)", line ([0-9]+), in ([A-Za-z_][A-Za-z0-9_]*)', stderr_text)
                if frames:
                    safe_frames = [f"{name}:{line}:{function}" for name, line, function in frames[-4:]]
                    print("Safe inference traceback: " + " > ".join(safe_frames))
                if safe_type == "KeyError":
                    keys = re.findall(r"""(?m)^KeyError: ['"]([^'"]{1,64})['"]""", stderr_text)
                    allowed_keys = {
                        "input_ids", "attention_mask", "token_type_ids", "model_type",
                        "architectures", "auto_map", "tokenizer_class", "vocab_file",
                        "src_lang", "tgt_lang", "lang_code_to_id", "decoder_start_token_id",
                        "<unk>", "<pad>", "</s>", "<s>",
                    }
                    if keys and keys[-1] in allowed_keys:
                        print("Safe KeyError key: " + keys[-1])
                allowed_types = {"RuntimeError", "ValueError", "TypeError", "ImportError", "AttributeError", "OSError", "KeyError", "AssertionError"}
                if safe_type in allowed_types:
                    raise RuntimeError(f"model_inference_runtime_{safe_type.lower()}")
                raise RuntimeError("model_inference_runtime_error")
            if not output_path.is_file():
                raise RuntimeError("model_output_file_missing")
            outputs = [json.loads(line) for line in output_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            translated = {str(row.get("id")): str(row.get("translated_text") or "").strip() for row in outputs}
            if not translated.get("body"):
                raise RuntimeError("empty_translation")
            model = outputs[0] if outputs else {}
            request_json(
                base + "/internal/complete", token, "POST",
                {
                    "job_id": job_id,
                    "translated_title": translated.get("title", ""),
                    "translated_summary": translated.get("summary", ""),
                    "translated_body": translated["body"],
                    "model_id": model.get("model_id", "ai4bharat/indictrans2"),
                    "model_revision": model.get("model_revision", ""),
                },
            )
        print("Translation stored in private Backblaze B2.")
        return 0
    except Exception as exc:
        code = str(exc)[:80] if isinstance(exc, RuntimeError) else type(exc).__name__
        try:
            request_json(base + "/internal/fail", token, "POST", {"job_id": job_id, "error_code": code})
        except Exception:
            pass
        print(f"Translation job failed ({code}); no article content was written to workflow logs.")
        return 1


def drain_jobs(first_job_path: Path, max_jobs: int = 5) -> int:
    """Process the already-claimed job, then claim and process a bounded queue batch."""
    if max_jobs < 1 or max_jobs > 20:
        raise ValueError("max_jobs must be between 1 and 20")
    processed = 0
    failures = 0
    for index in range(max_jobs):
        if index:
            first_job_path.unlink(missing_ok=True)
            claim_job(first_job_path)
            if not first_job_path.is_file():
                break
        result = process_job(first_job_path)
        processed += 1
        first_job_path.unlink(missing_ok=True)
        if result != 0:
            failures += 1
            # Do not reclaim the same failed job repeatedly in one batch. The
            # next scheduled or event-triggered run will retry it safely.
            break
    print(f"Queue batch finished: {processed} job(s) processed; {failures} failed.")
    return 1 if failures else 0


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: process_private_queue.py claim <job.json> | process <job.json> | drain <job.json> [max_jobs]")
        return 2
    mode = sys.argv[1]
    path = Path(sys.argv[2])
    if mode == "claim":
        return claim_job(path)
    if mode == "process":
        return process_job(path)
    if mode == "drain":
        maximum = int(sys.argv[3]) if len(sys.argv) > 3 else 5
        return drain_jobs(path, maximum)
    print("Unknown command.")
    return 2


if __name__ == "__main__":
    sys.exit(main())
