
from abc import ABC, abstractmethod
from typing import Sequence


class LLMProviderError(RuntimeError):
    """Raised when an LLM provider cannot generate a response."""


class LLMProvider(ABC):
    """Common interface for all LLM providers."""

    @abstractmethod
    def generate_answer(
        self,
        question: str,  
        context: str,
        history: Sequence[dict[str, str]] | None = None,
    ) -> str:
        """
        Generate an answer using the supplied retrieved context.

        Args:
            question: User's question.
            context: Retrieved document chunks with source labels.
            history: Optional conversation history.

        Returns:
            Generated answer as plain text.
        """
        raise NotImplementedError
