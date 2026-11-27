import pytest

from app.rag.ingestion.text_chunker import chunk_text


def test_empty_text_returns_no_chunks():
    assert chunk_text("   ") == []


def test_chunks_cover_long_text():
    text = ("Society event information. " * 100).strip()
    chunks = chunk_text(text, chunk_size=300, overlap=50)
    assert len(chunks) > 1
    assert all(chunk.text for chunk in chunks)
    assert all(len(chunk.text) <= 300 for chunk in chunks)


def test_invalid_overlap_rejected():
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=100, overlap=100)
