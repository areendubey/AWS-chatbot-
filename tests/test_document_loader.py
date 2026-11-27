from pathlib import Path
import pytest

from app.rag.ingestion.document_loader import load_document


def test_empty_file_rejected(tmp_path: Path):
    file_path = tmp_path / "empty.txt"
    file_path.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        load_document(file_path)


def test_unsupported_file_rejected(tmp_path: Path):
    file_path = tmp_path / "script.exe"
    file_path.write_text("not a document")
    with pytest.raises(ValueError, match="Unsupported"):
        load_document(file_path)


def test_utf8_txt_loaded(tmp_path: Path):
    file_path = tmp_path / "notice.txt"
    file_path.write_text("Annual tech fest on campus.", encoding="utf-8")
    document = load_document(file_path)
    assert document.pages[0].text == "Annual tech fest on campus."
    assert document.content_type == "txt"
