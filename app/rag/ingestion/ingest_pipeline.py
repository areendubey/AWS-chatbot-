from __future__ import annotations
from datetime import date, datetime, time, timezone
from hashlib import sha256
from math import isfinite
from pathlib import Path
import uuid
from qdrant_client import models
from .document_loader import load_document
from .embedding_generator import EmbeddingGenerator
from .qdrant_store import QdrantStore
from .text_chunker import chunk_text

_NAMESPACE = uuid.UUID("a67e82a0-35b1-4cb0-a3e7-53e74f9b73cb")

def _stable_uuid(value: str) -> str:
    return str(uuid.uuid5(_NAMESPACE, value))

def _event_date_timestamp(value: str | None) -> int | None:
    if value is None:
        return None
    parsed = date.fromisoformat(value)
    return int(datetime.combine(parsed, time.min, tzinfo=timezone.utc).timestamp())

class IngestionPipeline:
    def __init__(self, store: QdrantStore, embedder: EmbeddingGenerator, *,
                 chunk_size: int = 1200, chunk_overlap: int = 180,
                 max_file_bytes: int = 20 * 1024 * 1024) -> None:
        if chunk_size < 200 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("Invalid chunk_size/chunk_overlap configuration.")
        if max_file_bytes <= 0:
            raise ValueError("max_file_bytes must be positive")
        self.store, self.embedder = store, embedder
        self.chunk_size, self.chunk_overlap = chunk_size, chunk_overlap
        self.max_file_bytes = max_file_bytes

    def ingest_file(self, file_path: Path, *, approved: bool,
                    category: str | None = None, event_date: str | None = None) -> dict:
        if not approved:
            raise ValueError("Refusing to index unapproved content.")
        event_ts = _event_date_timestamp(event_date)
        loaded = load_document(file_path, max_bytes=self.max_file_bytes)
        stat = loaded.path.stat()
        if stat.st_size <= 0 or stat.st_size > self.max_file_bytes:
            raise ValueError(f"Invalid file size for {loaded.filename}: {stat.st_size} bytes")

        digest, chunks, global_index = sha256(), [], 0
        for page in loaded.pages:
            page_text = page.text or ""
            digest.update(f"\n---PAGE:{page.page_number}---\n".encode("utf-8"))
            digest.update(page_text.encode("utf-8"))
            for chunk in chunk_text(page_text, chunk_size=self.chunk_size, overlap=self.chunk_overlap):
                chunks.append((page.page_number, global_index, chunk))
                global_index += 1
        if not chunks:
            raise ValueError(f"No extractable text found in {loaded.filename}; scanned PDFs may need OCR.")

        content_hash = digest.hexdigest()
        # Include chunking configuration in the indexed version. This forces a
        # rebuild when chunking settings/algorithm change, even if source text did not.
        version_material = (
            f"{content_hash}|chunker-v2|size={self.chunk_size}|overlap={self.chunk_overlap}"
        )
        document_version = sha256(version_material.encode("utf-8")).hexdigest()

        # Filename-based ID is stable across machines; use unique filenames in the upload set.
        source_id = _stable_uuid(loaded.filename.casefold())
        versions = self.store.get_existing_versions(source_id)
        if document_version in versions:
            return {"status": "unchanged", "filename": loaded.filename,
                    "source_document_id": source_id, "document_version": document_version, "chunks": len(chunks)}

        vectors = self.embedder.encode([chunk.text for _, _, chunk in chunks])
        if len(vectors) != len(chunks):
            raise RuntimeError("Embedding count does not match chunk count.")

        now = datetime.now(timezone.utc).isoformat()
        points = []
        for (page_no, global_no, chunk), vector in zip(chunks, vectors):
            values = [float(v) for v in vector]
            if len(values) != self.embedder.dimension or not all(isfinite(v) for v in values):
                raise RuntimeError(f"Invalid embedding at global chunk {global_no}.")
            identity = f"{source_id}:{document_version}:{page_no}:{global_no}:{chunk.chunk_index}"
            payload = {
                "text": chunk.text, "source_document_id": source_id,
                "source_filename": loaded.filename, "source_path": loaded.filename,
                "content_type": loaded.content_type, "page_number": int(page_no),
                "chunk_index": int(chunk.chunk_index), "global_chunk_index": int(global_no),
                "start_char": int(chunk.start_char), "end_char": int(chunk.end_char),
                "document_version": document_version, "content_hash": content_hash,
                "approved": True, "is_active": False, "category": category,
                "event_date": event_date, "event_date_ts": event_ts,
                "file_size_bytes": int(stat.st_size), "ingested_at": now,
            }
            points.append(models.PointStruct(
                id=_stable_uuid(identity), vector=values, payload=payload
            ))

        # New version is staged inactive; the previous active version remains searchable
        # if embedding or upsert fails.
        self.store.upsert_points(points)
        self.store.set_version_active(source_id, document_version, active=True)
        self.store.deactivate_other_versions(source_id, keep_version=document_version)
        return {"status": "ingested", "filename": loaded.filename,
                "source_document_id": source_id, "document_version": document_version,
                "chunks": len(points)}
