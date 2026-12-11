"""Small synchronous client for local Ollama chat generation."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
import logging
import time
from typing import Any

import httpx
import ollama

DEFAULT_MODEL = "llama3.2:3b"
DEFAULT_HOST = "http://localhost:11434"
DEFAULT_TIMEOUT_SECONDS = 120.0
DEFAULT_KEEP_ALIVE = "10m"
DEFAULT_NUM_PREDICT = 384
logger = logging.getLogger(__name__)


class OllamaLLMError(RuntimeError):
    """Base error for local Ollama generation failures."""


class OllamaInputError(ValueError):
    """Raised when the prompt or client configuration is invalid."""


class OllamaConnectionError(OllamaLLMError):
    """Raised when the Ollama service cannot be reached."""


class OllamaTimeoutError(OllamaLLMError):
    """Raised when an Ollama request exceeds its configured timeout."""


class OllamaRequestError(OllamaLLMError):
    """Raised when Ollama rejects or fails a generation request."""


class OllamaResponseError(OllamaLLMError):
    """Raised when the SDK response does not contain usable answer text."""


class OllamaLLM:
    """Generate text using a local Ollama model, without RAG integration."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        host: str = DEFAULT_HOST,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        client: Any | None = None,
    ) -> None:
        if not isinstance(model, str) or not model.strip():
            raise OllamaInputError("model must be a non-empty string")
        if not isinstance(host, str) or not host.strip():
            raise OllamaInputError("host must be a non-empty string")
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or timeout_seconds <= 0
        ):
            raise OllamaInputError("timeout_seconds must be a positive number")

        self.model = model.strip()
        self.host = host.strip()
        self.timeout_seconds = float(timeout_seconds)
        self._client = client or ollama.Client(
            host=self.host,
            timeout=self.timeout_seconds,
        )

    def generate_response(self, prompt: str) -> str:
        """Send one user prompt and return the assistant's non-empty text."""
        if not isinstance(prompt, str):
            raise OllamaInputError("prompt must be a string")
        if not prompt.strip():
            raise OllamaInputError("prompt must not be empty")

        started = time.perf_counter()
        try:
            response = self._client.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                stream=False,
                keep_alive=DEFAULT_KEEP_ALIVE,
                options={"num_predict": DEFAULT_NUM_PREDICT},
            )
        except httpx.TimeoutException as exc:
            raise OllamaTimeoutError(
                f"Ollama did not respond within {self.timeout_seconds:g} seconds"
            ) from exc
        except (ConnectionError, httpx.ConnectError) as exc:
            raise OllamaConnectionError(
                "Could not connect to Ollama. Confirm that the local Ollama service is running."
            ) from exc
        except (ollama.ResponseError, ollama.RequestError) as exc:
            raise OllamaRequestError(f"Ollama could not generate a response: {exc}") from exc
        except Exception as exc:
            raise OllamaRequestError(f"Ollama request failed: {exc}") from exc

        message = response.get("message") if isinstance(response, Mapping) else getattr(response, "message", None)
        content = message.get("content") if isinstance(message, Mapping) else getattr(message, "content", None)
        if not isinstance(content, str) or not content.strip():
            raise OllamaResponseError("Ollama returned no usable message content")
        logger.info(
            "Ollama generation completed: model=%s elapsed_ms=%.2f output_chars=%d",
            self.model,
            (time.perf_counter() - started) * 1000,
            len(content),
        )
        return content.strip()

    def generate_response_stream(self, prompt: str) -> Iterator[str]:
        """Yield text fragments from Ollama while preserving the same limits."""
        if not isinstance(prompt, str):
            raise OllamaInputError("prompt must be a string")
        if not prompt.strip():
            raise OllamaInputError("prompt must not be empty")

        started = time.perf_counter()
        output_chars = 0
        try:
            responses = self._client.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                stream=True,
                keep_alive=DEFAULT_KEEP_ALIVE,
                options={"num_predict": DEFAULT_NUM_PREDICT},
            )
            for response in responses:
                message = (
                    response.get("message")
                    if isinstance(response, Mapping)
                    else getattr(response, "message", None)
                )
                content = (
                    message.get("content")
                    if isinstance(message, Mapping)
                    else getattr(message, "content", None)
                )
                if isinstance(content, str) and content:
                    output_chars += len(content)
                    yield content
        except httpx.TimeoutException as exc:
            raise OllamaTimeoutError(
                f"Ollama did not respond within {self.timeout_seconds:g} seconds"
            ) from exc
        except (ConnectionError, httpx.ConnectError) as exc:
            raise OllamaConnectionError(
                "Could not connect to Ollama. Confirm that the local Ollama service is running."
            ) from exc
        except (ollama.ResponseError, ollama.RequestError) as exc:
            raise OllamaRequestError(f"Ollama could not generate a response: {exc}") from exc
        except OllamaLLMError:
            raise
        except Exception as exc:
            raise OllamaRequestError(f"Ollama streaming request failed: {exc}") from exc

        if output_chars == 0:
            raise OllamaResponseError("Ollama returned no usable message content")
        logger.info(
            "Ollama streaming generation completed: model=%s elapsed_ms=%.2f output_chars=%d",
            self.model,
            (time.perf_counter() - started) * 1000,
            output_chars,
        )
