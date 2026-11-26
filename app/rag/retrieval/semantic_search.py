from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from sentence_transformers import CrossEncoder, SentenceTransformer
from qdrant_client import QdrantClient, models

QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "society_documents"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

@dataclass
class SearchResult:
    id: Any
    payload: dict
    score: float                         # Cross-Encoder logit, not probability
    retrieval_score: float | None = None # Qdrant cosine similarity

class SemanticRetriever:
    def __init__(self, *, qdrant_url: str = QDRANT_URL,
                 collection_name: str = COLLECTION_NAME,
                 embedding_model_name: str = EMBEDDING_MODEL,
                 reranker_model_name: str = RERANKER_MODEL,
                 require_approved: bool = True, require_active: bool = True):
        print("Connecting to Qdrant...")
        self.client = QdrantClient(url=qdrant_url)
        self.collection_name = collection_name
        self.require_approved, self.require_active = require_approved, require_active
        if not self.client.collection_exists(collection_name=collection_name):
            self.client.close()
            raise ValueError(f"Qdrant collection '{collection_name}' does not exist.")
        print("Loading embedding model...")
        self.embedding_model = SentenceTransformer(embedding_model_name)
        print("Loading Cross-Encoder reranker...")
        self.reranker = CrossEncoder(reranker_model_name)
        print("Semantic Retriever initialized successfully!")

    def _base_filter(self):
        must = []
        if self.require_approved:
            must.append(models.FieldCondition(key="approved", match=models.MatchValue(value=True)))
        if self.require_active:
            must.append(models.FieldCondition(key="is_active", match=models.MatchValue(value=True)))
        return models.Filter(must=must) if must else None

    def search(self, query: str, limit: int = 5, candidate_limit: int = 20,
               *, category: str | None = None) -> list[SearchResult]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")
        if limit < 1 or candidate_limit < limit:
            raise ValueError("Require limit >= 1 and candidate_limit >= limit.")
        query = query.strip()
        vector = self.embedding_model.encode(query, normalize_embeddings=True).tolist()

        base_filter = self._base_filter()
        must = list(base_filter.must or []) if base_filter is not None else []
        if category:
            must.append(models.FieldCondition(key="category", match=models.MatchValue(value=category)))
        query_filter = models.Filter(must=must) if must else None

        response = self.client.query_points(
            collection_name=self.collection_name, query=vector, query_filter=query_filter,
            limit=candidate_limit, with_payload=True, with_vectors=False,
        )
        candidates, pairs = [], []
        for point in response.points:
            payload = point.payload or {}
            text = payload.get("text")
            if isinstance(text, str) and text.strip():
                candidates.append(point)
                pairs.append([query, text])
        if not pairs:
            return []

        scores = self.reranker.predict(pairs, show_progress_bar=False)
        ranked = [
            SearchResult(id=point.id, payload=point.payload or {}, score=float(score),
                         retrieval_score=float(point.score))
            for point, score in zip(candidates, scores)
        ]
        ranked.sort(key=lambda item: item.score, reverse=True)

        # Defensive deduplication; normal ingestion already creates deterministic IDs.
        output, seen = [], set()
        for item in ranked:
            p = item.payload
            source_id = p.get("source_document_id")
            if source_id is None:
                key = ("point", item.id)
            else:
                key = (source_id, p.get("document_version"), p.get("page_number"),
                       p.get("global_chunk_index", p.get("chunk_index")))
            if key in seen:
                continue
            seen.add(key)
            output.append(item)
            if len(output) == limit:
                break
        return output

    def close(self) -> None:
        self.client.close()
