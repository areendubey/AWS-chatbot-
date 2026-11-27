# Society Chatbot — File-based RAG ingestion

This module implements the Member 2 ingestion/retrieval component. It does not implement a website upload UI or public API route.

## Supported formats

- PDF: text-based PDFs via `pypdf`
- DOCX: paragraphs and tables via `python-docx`
- TXT: UTF-8 text

Scanned/image-only PDFs are rejected with a clear message. OCR is not enabled in this baseline.

## Install dependencies

Add these to the existing project dependencies in `pyproject.toml` (do not replace the rest of the team's dependency list):

```toml
"pypdf>=5.0.0",
"python-docx>=1.1.2",
"sentence-transformers>=3.3.0",
"qdrant-client>=1.12.0",
```

Resolve and lock exact compatible versions with the team lockfile. Do not use floating `latest` versions in release images.

## Environment

PowerShell:

```powershell
$env:QDRANT_URL="http://localhost:6333"
$env:QDRANT_COLLECTION="society_documents"
$env:EMBEDDING_MODEL="sentence-transformers/all-MiniLM-L6-v2"
```

If using a secured Qdrant instance, set `QDRANT_API_KEY` as an environment variable. Never commit it.

## Input folder

Create a local test folder (outside source code):

```text
data/
  approved_documents/
    events.pdf
    society_rules.docx
    registration_notice.txt
```

Do not commit private society documents unless the team has explicitly approved doing so.

## Run ingestion

Only ingest documents that have been approved for student-facing retrieval:

```powershell
python scripts/ingest_documents.py data/approved_documents --approved
```

Optional shared metadata:

```powershell
python scripts/ingest_documents.py data/approved_documents --approved --category technical
```

For one file with an event date:

```powershell
python scripts/ingest_documents.py data/approved_documents/events.pdf --approved --category technical --event-date 2026-12-15
```

The category/date CLI flags apply to every file in that invocation. Do not use them for a mixed folder unless the metadata is genuinely shared. A later iteration should read per-document metadata from the authoritative event store or validated sidecar manifest.

## Search example

```python
from app.rag.retrieval.semantic_search import SemanticRetriever

retriever = SemanticRetriever()
hits = retriever.search("What programming workshops are available?", limit=5)

for hit in hits:
    print(hit.payload["source_filename"])
    print(hit.payload["text"])
    print(hit.score)
```

## Important design notes

- Qdrant is the semantic index, not the authoritative source for event dates, venues, registration deadlines or approval state. The project specification assigns critical structured facts to the SQL/event source of truth.
- The CLI's `--approved` flag is a local operational confirmation, not a replacement for the future admin approval workflow.
- New content versions are staged inactive, activated after successful upsert, then older versions are deactivated.
- Re-running an unchanged file is idempotent.
- Source identity in this starter is based on the filename. If two different folders contain the same filename, ingest them separately or extend identity to a stable logical document ID supplied by the upstream system.
- Original files should remain in controlled file/object storage. Qdrant stores chunks, vectors and metadata.
- Character chunking is a simple baseline. Evaluate chunk size/overlap on the team's retrieval dataset before release.
- The embedding model is fixed to 384 dimensions in this starter; changing the model/dimension requires a collection migration/reindex plan.
- PDF extraction cannot read scanned images; add OCR only as a separately tested feature.
- Apply upload MIME sniffing, authentication, authorization, malware scanning and request-level limits at the receiving upload/API boundary. This module performs local file validation but is not a public upload endpoint.

## Tests

```powershell
pytest -q
```
