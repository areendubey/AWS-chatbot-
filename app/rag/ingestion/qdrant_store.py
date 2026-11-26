from __future__ import annotations
from qdrant_client import QdrantClient, models

class QdrantStore:
    def __init__(self, url: str, collection_name: str, vector_size: int, api_key: str | None = None):
        if vector_size <= 0:
            raise ValueError("vector_size must be positive")
        self.client = QdrantClient(url=url, api_key=api_key)
        self.collection_name, self.vector_size = collection_name, vector_size
        self.ensure_collection()
        self.ensure_payload_indexes()

    def ensure_collection(self) -> None:
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(size=self.vector_size, distance=models.Distance.COSINE),
            )
            return
        info = self.client.get_collection(self.collection_name)
        size = getattr(info.config.params.vectors, "size", None)
        if size is None:
            raise ValueError("Collection does not use the expected single unnamed dense vector.")
        if size != self.vector_size:
            raise ValueError(f"Collection vector size is {size}, expected {self.vector_size}. Do not delete the collection.")

    def ensure_payload_indexes(self) -> None:
        indexes = {
            "source_document_id": models.PayloadSchemaType.KEYWORD,
            "document_version": models.PayloadSchemaType.KEYWORD,
            "source_filename": models.PayloadSchemaType.KEYWORD,
            "content_type": models.PayloadSchemaType.KEYWORD,
            "approved": models.PayloadSchemaType.BOOL,
            "is_active": models.PayloadSchemaType.BOOL,
            "category": models.PayloadSchemaType.KEYWORD,
            "event_date": models.PayloadSchemaType.KEYWORD,
            "event_date_ts": models.PayloadSchemaType.INTEGER,
            "page_number": models.PayloadSchemaType.INTEGER,
            "chunk_index": models.PayloadSchemaType.INTEGER,
            "global_chunk_index": models.PayloadSchemaType.INTEGER,
        }
        for field, schema in indexes.items():
            self.client.create_payload_index(
                collection_name=self.collection_name, field_name=field, field_schema=schema, wait=True
            )

    def get_existing_versions(self, source_document_id: str) -> list[str]:
        filt = models.Filter(must=[models.FieldCondition(
            key="source_document_id", match=models.MatchValue(value=source_document_id)
        )])
        versions, offset = set(), None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection_name, scroll_filter=filt, limit=256, offset=offset,
                with_payload=["document_version"], with_vectors=False
            )
            for point in points:
                version = (point.payload or {}).get("document_version")
                if version:
                    versions.add(version)
            if offset is None:
                break
        return sorted(versions)

    def upsert_points(self, points: list[models.PointStruct]) -> None:
        if points:
            self.client.upsert(collection_name=self.collection_name, points=points, wait=True)

    def set_version_active(self, source_document_id: str, document_version: str, *, active: bool) -> None:
        filt = models.Filter(must=[
            models.FieldCondition(key="source_document_id", match=models.MatchValue(value=source_document_id)),
            models.FieldCondition(key="document_version", match=models.MatchValue(value=document_version)),
        ])
        self.client.set_payload(
            collection_name=self.collection_name, payload={"is_active": active}, points=filt, wait=True
        )

    def deactivate_other_versions(self, source_document_id: str, keep_version: str) -> None:
        filt = models.Filter(must=[
            models.FieldCondition(key="source_document_id", match=models.MatchValue(value=source_document_id))
        ])
        offset, ids = None, []
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection_name, scroll_filter=filt, limit=256, offset=offset,
                with_payload=["document_version"], with_vectors=False
            )
            ids.extend(p.id for p in points if (p.payload or {}).get("document_version") != keep_version)
            if offset is None:
                break
        if ids:
            self.client.set_payload(
                collection_name=self.collection_name, payload={"is_active": False}, points=ids, wait=True
            )

    def close(self) -> None:
        self.client.close()
