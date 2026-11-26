from __future__ import annotations

from sentence_transformers import SentenceTransformer


class EmbeddingGenerator:
    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        *,
        expected_dimension: int = 384,
        batch_size: int = 32,
    ) -> None:
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self.dimension = self.model.get_sentence_embedding_dimension()
        self.batch_size = batch_size

        if self.dimension != expected_dimension:
            raise ValueError(
                f"Embedding dimension mismatch: model returned {self.dimension}, "
                f"expected {expected_dimension}."
            )

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        vectors = self.model.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        if len(vectors) != len(texts):
            raise RuntimeError("Embedding count does not match input text count.")

        output = []
        for vector in vectors:
            values = vector.tolist()
            if len(values) != self.dimension:
                raise RuntimeError("An embedding has an unexpected dimension.")
            output.append(values)
        return output
