"""Conservative text chunking for IndicTrans2's 256-token sequence limit."""

from __future__ import annotations

import re

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?।॥])\\s+")


def _split_long_unit(unit: str, max_chars: int) -> list[str]:
    words = unit.split()
    if not words:
        return []
    result: list[str] = []
    current = ""
    for word in words:
        if len(word) > max_chars:
            if current:
                result.append(current)
                current = ""
            result.extend(word[i : i + max_chars] for i in range(0, len(word), max_chars))
            continue
        proposed = f"{current} {word}" if current else word
        if len(proposed) > max_chars and current:
            result.append(current)
            current = word
        else:
            current = proposed
    if current:
        result.append(current)
    return result


def chunk_text(text: str, max_chars: int = 420) -> list[str]:
    """Split a document into small chunks while retaining paragraph order."""
    if max_chars < 40:
        raise ValueError("max_chars must be at least 40")
    if not text or not text.strip():
        return []
    chunks: list[str] = []
    for paragraph in re.split(r"\\n\\s*\\n", text.strip()):
        paragraph = re.sub(r"\\s+", " ", paragraph).strip()
        if not paragraph:
            continue
        sentences = [part.strip() for part in _SENTENCE_BOUNDARY.split(paragraph) if part.strip()]
        current = ""
        for sentence in sentences or [paragraph]:
            units = _split_long_unit(sentence, max_chars) if len(sentence) > max_chars else [sentence]
            for unit in units:
                proposed = f"{current} {unit}" if current else unit
                if len(proposed) > max_chars and current:
                    chunks.append(current)
                    current = unit
                else:
                    current = proposed
        if current:
            chunks.append(current)
    return chunks
