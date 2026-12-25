"""Command-line interface for one-shot and JSONL batch translation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .engine import IndicTrans2Engine
from .io import read_jsonl, write_jsonl
from .languages import DISPLAY_NAMES, LANGUAGES, normalize_language
from .routing import select_model


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nt-translator",
        description="Translate between English and Indic languages with AI4Bharat IndicTrans2.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)
    one = subparsers.add_parser("text", help="Translate a single text string")
    one.add_argument("--source", required=True)
    one.add_argument("--target", required=True)
    one.add_argument("--text", required=True)
    one.add_argument("--batch-size", type=int, default=4)
    batch = subparsers.add_parser("batch", help="Translate a JSONL file")
    batch.add_argument("--source", required=True)
    batch.add_argument("--target", required=True)
    batch.add_argument("--input", required=True)
    batch.add_argument("--output", required=True)
    batch.add_argument("--batch-size", type=int, default=4)
    batch.add_argument("--max-chunk-chars", type=int, default=420)
    subparsers.add_parser("languages", help="List supported language aliases")
    return parser


def _translate_batch(args: argparse.Namespace) -> int:
    source = normalize_language(args.source)
    target = normalize_language(args.target)
    spec = select_model(source, target)
    engine = IndicTrans2Engine(batch_size=args.batch_size, max_chunk_chars=args.max_chunk_chars)
    total = 0

    def translated_records():
        nonlocal total
        for record in read_jsonl(args.input):
            translated = engine.translate(record["text"], source, target)
            output: dict[str, Any] = {
                "id": record["id"],
                "source_language": source,
                "target_language": target,
                "translated_text": translated,
                "model_id": spec.repo_id,
                "model_revision": spec.revision,
            }
            total += 1
            yield output

    write_jsonl(args.output, translated_records())
    print(f"Translated {total} records to {Path(args.output)} using {spec.repo_id}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "languages":
            for alias, code in sorted(LANGUAGES.items()):
                print(f"{alias:10} {code:12} {DISPLAY_NAMES[alias]}")
            return 0
        if args.command == "text":
            source = normalize_language(args.source)
            target = normalize_language(args.target)
            engine = IndicTrans2Engine(batch_size=args.batch_size)
            print(engine.translate(args.text, source, target))
            return 0
        if args.command == "batch":
            return _translate_batch(args)
    except (ValueError, TypeError, FileNotFoundError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
