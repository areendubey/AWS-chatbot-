from __future__ import annotations
import argparse
from datetime import date
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.rag.ingestion.embedding_generator import EmbeddingGenerator
from app.rag.ingestion.ingest_pipeline import IngestionPipeline
from app.rag.ingestion.qdrant_store import QdrantStore

SUPPORTED = {".pdf", ".docx", ".txt"}

def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest approved PDF, DOCX and TXT files into Qdrant.")
    parser.add_argument("path", type=Path, help="Document file or directory")
    parser.add_argument("--approved", action="store_true", help="Confirm documents are approved for student retrieval")
    parser.add_argument("--category", default=None)
    parser.add_argument("--event-date", default=None, help="ISO date YYYY-MM-DD")
    parser.add_argument("--chunk-size", type=int, default=int(os.getenv("RAG_CHUNK_SIZE", "1200")))
    parser.add_argument("--chunk-overlap", type=int, default=int(os.getenv("RAG_CHUNK_OVERLAP", "180")))
    args = parser.parse_args()

    if not args.approved:
        parser.error("Ingestion is disabled unless --approved is supplied.")
    if args.event_date:
        try:
            date.fromisoformat(args.event_date)
        except ValueError:
            parser.error("--event-date must use YYYY-MM-DD format")
    if args.chunk_size < 200 or args.chunk_overlap < 0 or args.chunk_overlap >= args.chunk_size:
        parser.error("Invalid chunk size/overlap configuration.")

    path = args.path.expanduser()
    if path.is_symlink() or not path.exists():
        parser.error("Path must exist and must not be a symbolic link.")
    if path.is_file():
        candidates = [path]
    elif path.is_dir():
        candidates = sorted(p for p in path.rglob("*") if p.is_file() and not p.is_symlink())
    else:
        parser.error("Path must be a regular file or directory.")
    candidates = [p for p in candidates if p.suffix.lower() in SUPPORTED]
    if not candidates:
        print("No supported PDF, DOCX or TXT files found.")
        return 0

    embedder = EmbeddingGenerator(
        model_name=os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
        expected_dimension=384,
    )
    store = QdrantStore(
        url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        collection_name=os.getenv("QDRANT_COLLECTION", "society_documents"),
        vector_size=embedder.dimension,
        api_key=os.getenv("QDRANT_API_KEY") or None,
    )
    pipeline = IngestionPipeline(store, embedder, chunk_size=args.chunk_size,
                                 chunk_overlap=args.chunk_overlap)
    succeeded = failed = 0
    try:
        for candidate in candidates:
            try:
                result = pipeline.ingest_file(candidate, approved=True,
                                              category=args.category, event_date=args.event_date)
                print(f"[{result['status'].upper()}] {result['filename']} — {result['chunks']} chunks")
                succeeded += 1
            except Exception as exc:
                failed += 1
                print(f"[FAILED] {candidate.name}: {type(exc).__name__}: {exc}")
    finally:
        store.close()
    print(f"\nIngestion summary: {succeeded} succeeded, {failed} failed.")
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(main())
