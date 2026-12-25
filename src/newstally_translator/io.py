"""JSONL input/output helpers; preserve stable record IDs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator


def read_jsonl(path: str | Path) -> Iterator[dict[str, Any]]:
    input_path = Path(path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    with input_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_number}: {exc.msg}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"Line {line_number} must be a JSON object")
            if "id" not in record or "text" not in record:
                raise ValueError(f"Line {line_number} must contain 'id' and 'text'")
            if not isinstance(record["text"], str):
                raise ValueError(f"Line {line_number}: 'text' must be a string")
            yield record


def write_jsonl(path: str | Path, records: Iterator[dict[str, Any]]) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\\n")
