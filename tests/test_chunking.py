import pytest

from newstally_translator.chunking import chunk_text


def test_empty_text_returns_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("  \n ") == []


def test_short_paragraph_is_kept_in_one_chunk():
    assert chunk_text("One sentence. Another sentence.") == ["One sentence. Another sentence."]


def test_long_text_is_split_without_losing_words():
    text = " ".join(["translation"] * 180)
    chunks = chunk_text(text, max_chars=80)
    assert len(chunks) > 1
    assert " ".join(chunks).split() == text.split()
    assert all(len(chunk) <= 80 for chunk in chunks)


def test_paragraphs_keep_a_boundary():
    assert chunk_text("First paragraph.\n\nSecond paragraph.") == [
        "First paragraph.",
        "Second paragraph.",
    ]


def test_minimum_chunk_size_is_enforced():
    with pytest.raises(ValueError):
        chunk_text("This is a test", max_chars=10)
