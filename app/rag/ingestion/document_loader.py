from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

from docx import Document as DocxDocument
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


@dataclass(frozen=True)
class LoadedDocument:
    path: Path
    filename: str
    content_type: str
    pages: list[ExtractedPage]


def normalize_text(text: str) -> str:
    """Normalize line endings and whitespace without destroying paragraph boundaries."""
    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_document(path: Path, *, max_bytes: int = 20 * 1024 * 1024) -> LoadedDocument:
    path = path.expanduser()

    if path.is_symlink():
        raise ValueError(f"Symbolic links are not accepted: {path.name}")
    if not path.exists() or not path.is_file():
        raise ValueError(f"Not a regular file: {path}")
    if path.stat().st_size == 0:
        raise ValueError(f"File is empty: {path.name}")
    if path.stat().st_size > max_bytes:
        raise ValueError(f"File exceeds {max_bytes} byte limit: {path.name}")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{suffix}'. Supported: PDF, DOCX, TXT."
        )

    pages: list[ExtractedPage] = []

    if suffix == ".pdf":
        try:
            reader = PdfReader(str(path), strict=True)
            if reader.is_encrypted:
                try:
                    result = reader.decrypt("")
                except Exception as exc:
                    raise ValueError(f"Encrypted PDF cannot be opened: {path.name}") from exc
                if result == 0:
                    raise ValueError(f"Password-protected PDF is unsupported: {path.name}")

            for index, page in enumerate(reader.pages, start=1):
                try:
                    text = normalize_text(page.extract_text() or "")
                except Exception as exc:
                    raise ValueError(
                        f"Could not extract PDF page {index} from {path.name}"
                    ) from exc
                if text:
                    pages.append(ExtractedPage(index, text))
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Invalid or corrupted PDF: {path.name}") from exc

        if not pages:
            raise ValueError(
                f"No extractable text in {path.name}. It may be scanned; OCR is not enabled."
            )

    elif suffix == ".docx":
        try:
            doc = DocxDocument(str(path))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            # Include table content, which is commonly used in event schedules.
            for table in doc.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        parts.append(" | ".join(cells))
            text = normalize_text("\n\n".join(parts))
        except Exception as exc:
            raise ValueError(f"Invalid or corrupted DOCX: {path.name}") from exc

        if not text:
            raise ValueError(f"No extractable text in DOCX: {path.name}")
        pages.append(ExtractedPage(1, text))

    else:  # TXT
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError(f"TXT must be UTF-8 encoded: {path.name}") from exc
        text = normalize_text(text)
        if not text:
            raise ValueError(f"No extractable text in TXT: {path.name}")
        pages.append(ExtractedPage(1, text))

    return LoadedDocument(
        path=path.resolve(),
        filename=path.name,
        content_type=suffix.lstrip("."),
        pages=pages,
    )
