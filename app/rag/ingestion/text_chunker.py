from __future__ import annotations
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class TextChunk:
    text: str
    chunk_index: int
    start_char: int
    end_char: int

def _normalise(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()

def _boundary(text: str, start: int, hard_end: int, minimum: int) -> int:
    window = text[minimum:hard_end]
    paragraphs = [m.end() for m in re.finditer(r"\n\s*\n", window)]
    if paragraphs:
        return minimum + paragraphs[-1]
    sentences = [m.end() for m in re.finditer(r"""(?<=[.!?])["')\]]?\s+""", window)]
    if sentences:
        return minimum + sentences[-1]
    pos = window.rfind("\n")
    if pos < 0:
        pos = window.rfind(" ")
    return minimum + pos + 1 if pos >= 0 else hard_end

def chunk_text(text: str, *, chunk_size: int = 1200, overlap: int = 180) -> list[TextChunk]:
    """Paragraph/sentence-aware chunking. Sizes and offsets are character-based."""
    if chunk_size < 200:
        raise ValueError("chunk_size must be at least 200 characters")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")
    clean = _normalise(text)
    if not clean:
        return []
    result, start, index, length = [], 0, 0, len(clean)
    while start < length:
        hard_end = min(start + chunk_size, length)
        end = hard_end if hard_end == length else _boundary(clean, start, hard_end, start + int(chunk_size * .60))
        raw = clean[start:end]
        piece = raw.strip()
        if piece:
            left = len(raw) - len(raw.lstrip())
            actual_start = start + left
            result.append(TextChunk(piece, index, actual_start, actual_start + len(piece)))
            index += 1
        if end >= length:
            break
        next_start = max(start + 1, end - overlap)
        while next_start < length and next_start > 0 and clean[next_start].isalnum() and clean[next_start-1].isalnum():
            next_start += 1
        while next_start < length and clean[next_start].isspace():
            next_start += 1
        start = next_start if next_start > start else end
    return result
