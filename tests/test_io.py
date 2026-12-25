import json

import pytest

from newstally_translator.io import read_jsonl, write_jsonl


def test_jsonl_round_trip(tmp_path):
    source = tmp_path / "input.jsonl"
    output = tmp_path / "nested" / "output.jsonl"
    source.write_text('{"id":"a1","text":"नमस्ते"}\n', encoding="utf-8")
    records = list(read_jsonl(source))
    write_jsonl(output, iter(records))
    assert json.loads(output.read_text(encoding="utf-8")) == {"id": "a1", "text": "नमस्ते"}


def test_invalid_json_is_reported(tmp_path):
    source = tmp_path / "bad.jsonl"
    source.write_text("not json\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):
        list(read_jsonl(source))


def test_missing_required_fields_are_reported(tmp_path):
    source = tmp_path / "missing.jsonl"
    source.write_text('{"id":"a1"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="id' and 'text"):
        list(read_jsonl(source))
