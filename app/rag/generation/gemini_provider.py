
import os
import time
from typing import Sequence

from dotenv import load_dotenv
from google import genai

from .llm_provider import LLMProvider, LLMProviderError
from .prompt_template import build_prompt


class GeminiProvider(LLMProvider):
    """Gemini implementation of the common LLM interface."""

    def __init__(
        self,
        model_name: str | None = None,
        temperature: float = 0.2,
        max_output_tokens: int = 1024,
        max_retries: int = 2,
    ) -> None:

        load_dotenv()

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise LLMProviderError(
                "GEMINI_API_KEY was not found. Check your .env file."
            )

        self.model_name = (
            model_name
            or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        )

        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        self.max_retries = max_retries

        if not 0 <= self.temperature <= 2:
            raise ValueError("temperature must be between 0 and 2.")

        if self.max_output_tokens < 1:
            raise ValueError("max_output_tokens must be positive.")

        if self.max_retries < 0:
            raise ValueError("max_retries cannot be negative.")

        try:
            self.client = genai.Client(api_key=api_key)
        except Exception as exc:
            raise LLMProviderError(
                "Could not initialize the Gemini client."
            ) from exc

    @staticmethod
    def _is_retryable(exc: Exception) -> bool:
        """Identify temporary API errors that may succeed on retry."""

        status_code = getattr(exc, "status_code", None)

        if status_code in {429, 500, 502, 503, 504}:
            return True

        message = str(exc).lower()

        retryable_markers = (
            "429",
            "500",
            "502",
            "503",
            "504",
            "resource_exhausted",
            "unavailable",
            "deadline_exceeded",
            "temporarily",
        )

        return any(marker in message for marker in retryable_markers)

    def generate_answer(
        self,
        question: str,
        context: str,
        history: Sequence[dict[str, str]] | None = None,
    ) -> str:

        prompt = build_prompt(
            question=question,
            context=context,
            history=history,
        )

        for attempt in range(self.max_retries + 1):

            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=genai.types.GenerateContentConfig(
                        temperature=self.temperature,
                        max_output_tokens=self.max_output_tokens,
                    ),
                )

                answer = response.text

                if not answer or not answer.strip():
                    raise LLMProviderError(
                        "Gemini returned an empty response."
                    )

                return answer.strip()

            except LLMProviderError:
                raise

            except Exception as exc:

                if (
                    self._is_retryable(exc)
                    and attempt < self.max_retries
                ):
                    # Bounded exponential backoff: 1s, then 2s.
                    time.sleep(2 ** attempt)
                    continue

                raise LLMProviderError(
                    f"Gemini generation failed using "
                    f"model '{self.model_name}'. "
                    f"Provider error: {exc}"
                ) from exc

        raise LLMProviderError(
            "Gemini generation failed after all retry attempts."
        )
