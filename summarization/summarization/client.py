import json

import httpx

from summarization.config import settings
from summarization.prompts import RETRY_SUFFIX, SYSTEM_PROMPT, build_user_prompt

REQUIRED_KEYS = ("history", "examination", "diagnosis", "medications", "suggestions")


class SummarizationError(Exception):
    pass


def _validate(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("response is not a JSON object")
    for key in REQUIRED_KEYS:
        if key not in data:
            raise ValueError(f"missing key: {key}")
    # Small models occasionally nest a field as an object (e.g. {"chief
    # complaint": "...", "duration": "..."}) instead of a plain string.
    # Catching that here lets the existing retry-once path handle it,
    # rather than it slipping through as an uncaught response-model
    # validation error at the FastAPI layer.
    for key in ("history", "examination", "diagnosis"):
        if not isinstance(data[key], str):
            raise ValueError(f"{key} must be a string")
    if not isinstance(data["medications"], list):
        raise ValueError("medications must be a list")
    if not isinstance(data["suggestions"], list):
        raise ValueError("suggestions must be a list")
    return data


class LLMClient:
    def generate_note(self, transcript: str) -> dict:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(transcript)},
        ]

        content = self._complete(messages)
        try:
            return _validate(json.loads(content))
        except (json.JSONDecodeError, ValueError):
            pass

        # Small models occasionally drift off-schema - one stricter retry
        # before giving up, rather than an open-ended retry loop.
        messages.append({"role": "assistant", "content": content})
        messages.append({"role": "user", "content": RETRY_SUFFIX})
        retry_content = self._complete(messages)
        try:
            return _validate(json.loads(retry_content))
        except (json.JSONDecodeError, ValueError) as exc:
            raise SummarizationError(f"LLM did not return valid JSON: {exc}") from exc

    def _complete(self, messages: list[dict]) -> str:
        try:
            response = httpx.post(
                f"{settings.llm_base_url}/chat/completions",
                json={
                    "model": settings.llm_model,
                    "messages": messages,
                    "response_format": {"type": "json_object"},
                    "stream": False,
                },
                timeout=settings.llm_timeout_seconds,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise SummarizationError(str(exc)) from exc
        return response.json()["choices"][0]["message"]["content"]
