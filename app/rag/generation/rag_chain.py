
from typing import Any, Sequence

from app.rag.retrieval.semantic_search import SemanticRetriever

from .gemini_provider import GeminiProvider
from .llm_provider import LLMProvider


INSUFFICIENT_INFORMATION = (
    "I couldn't find sufficient information about this in the "
    "available society documents. Please contact the organizing "
    "team for confirmation."
)


class RAGChain:
    """Connects semantic retrieval with an LLM provider."""

    def __init__(
        self,
        retriever: SemanticRetriever | None = None,
        llm_provider: LLMProvider | None = None,
        *,
        max_context_chars: int = 12000,
    ) -> None:

        if max_context_chars < 1:
            raise ValueError("max_context_chars must be positive.")

        # Initialize defaults only when not supplied.
        self.retriever = retriever or SemanticRetriever()
        self.llm_provider = llm_provider or GeminiProvider()

        self.max_context_chars = max_context_chars

    @staticmethod
    def _extract_source(
        result: Any,
        source_label: str,
    ) -> dict[str, Any]:
        """Extract source metadata from the existing SearchResult."""

        payload = result.payload or {}

        return {
            "source_id": source_label,
            "document_id": str(
                payload.get("source_document_id", "")
            ),
            "filename": payload.get(
                "source_filename",
                payload.get("source_path", "Unknown"),
            ),
            "page_number": payload.get("page_number"),
            "chunk_index": payload.get("chunk_index"),
            "source_url": payload.get("source_url"),
            "rerank_score": float(result.score),
        }

    def _prepare_context(
        self,
        results: list[Any],
    ) -> tuple[str, list[dict[str, Any]]]:
        """Convert retrieved chunks into labelled LLM context."""

        context_parts = []
        sources = []
        remaining_chars = self.max_context_chars

        for index, result in enumerate(results, start=1):

            payload = result.payload or {}
            document_text = payload.get("text", "")

            if not isinstance(document_text, str):
                continue

            document_text = document_text.strip()

            if not document_text:
                continue

            source_label = f"S{index}"

            source = self._extract_source(
                result,
                source_label,
            )

            source_description = (
                f"[{source_label}] "
                f"File: {source['filename']} | "
                f"Page: {source['page_number']} | "
                f"Chunk: {source['chunk_index']}"
            )

            section = (
                f"{source_description}\n"
                f"Content:\n{document_text}"
            )

            if len(section) > remaining_chars:
                if not context_parts:
                    # Preserve at least some content from the
                    # highest-ranked result.
                    section = section[:remaining_chars]
                    context_parts.append(section)
                    sources.append(source)

                break

            context_parts.append(section)
            sources.append(source)
            remaining_chars -= len(section)

            if remaining_chars <= 0:
                break

        return "\n\n---\n\n".join(context_parts), sources

    def answer(
        self,
        question: str,
        *,
        limit: int = 3,
        candidate_limit: int = 10,
        history: Sequence[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """
        Retrieve relevant chunks and generate a grounded answer.

        Returns:
            {
                "question": str,
                "answer": str,
                "sources": list,
                "status": str
            }
        """

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty.")

        if limit < 1:
            raise ValueError("limit must be at least 1.")

        if candidate_limit < limit:
            candidate_limit = limit

        question = question.strip()

        # STEP 1: Retrieve and rerank document chunks.
        retrieved_results = self.retriever.search(
            query=question,
            limit=limit,
            candidate_limit=candidate_limit,
        )

        if not retrieved_results:
            return {
                "question": question,
                "answer": INSUFFICIENT_INFORMATION,
                "sources": [],
                "status": "insufficient_evidence",
            }

        # STEP 2: Build labelled context and source metadata.
        context, sources = self._prepare_context(
            retrieved_results
        )

        if not context.strip():
            return {
                "question": question,
                "answer": INSUFFICIENT_INFORMATION,
                "sources": [],
                "status": "insufficient_evidence",
            }

        # STEP 3: Generate answer using the configured LLM.
        answer = self.llm_provider.generate_answer(
            question=question,
            context=context,
            history=history,
        )

        if not answer or not answer.strip():
            return {
                "question": question,
                "answer": INSUFFICIENT_INFORMATION,
                "sources": [],
                "status": "insufficient_evidence",
            }

        # STEP 4: Return answer and retrieved source metadata.
        return {
            "question": question,
            "answer": answer.strip(),
            "sources": sources,
            "status": "answered",
        }
