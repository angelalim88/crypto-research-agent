from __future__ import annotations

import os
from functools import lru_cache
from typing import Any, Type

import requests
from openai import APIConnectionError, APIError, RateLimitError
from langchain_openai import ChatOpenAI
from pydantic import BaseModel


class UpstreamLLMError(RuntimeError):
    """Raised when all configured LLM options fail."""


class LLMService:
    def __init__(self) -> None:
        self.api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        self.site_url = os.getenv("OPENROUTER_SITE_URL", "http://localhost:8501")
        self.app_name = os.getenv("OPENROUTER_APP_NAME", "Crypto Research Agent")
        self.default_model = os.getenv("OPENROUTER_DEFAULT_MODEL", "qwen/qwen3-8b:free")
        self.fallback_model = os.getenv("OPENROUTER_FALLBACK_MODEL", "openrouter/auto")

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": self.site_url,
            "X-OpenRouter-Title": self.app_name,
        }
        return headers

    @lru_cache(maxsize=1)
    def _available_models(self) -> list[str]:
        if not self.api_key:
            return []

        response = requests.get(
            f"{self.base_url}/models",
            headers=self._headers(),
            timeout=20,
        )
        response.raise_for_status()
        return [model["id"] for model in response.json().get("data", [])]

    @lru_cache(maxsize=1)
    def resolve_model(self) -> str:
        if not self.api_key:
            return self.default_model

        try:
            models = self._available_models()
            if self.default_model in models:
                return self.default_model

            qwen_free = next(
                (
                    model
                    for model in models
                    if "qwen" in model.lower()
                    and "qwen3" in model.lower()
                    and ":free" in model.lower()
                ),
                None,
            )
            if qwen_free:
                return qwen_free

            any_free = next(
                (model for model in models if ":free" in model.lower()),
                None,
            )
            if any_free:
                return any_free
        except requests.RequestException:
            return self.default_model

        return self.fallback_model

    @lru_cache(maxsize=1)
    def resolve_backup_model(self) -> str:
        if not self.api_key:
            return self.fallback_model

        try:
            models = self._available_models()
            primary = self.resolve_model()
            other_free = next(
                (
                    model
                    for model in models
                    if ":free" in model.lower() and model != primary
                ),
                None,
            )
            if other_free:
                return other_free
        except requests.RequestException:
            return self.fallback_model

        return self.fallback_model

    def candidate_models(self) -> list[str]:
        candidates = [
            self.resolve_model(),
            self.resolve_backup_model(),
            self.fallback_model,
        ]
        unique_candidates: list[str] = []
        for candidate in candidates:
            if candidate and candidate not in unique_candidates:
                unique_candidates.append(candidate)
        return unique_candidates

    def get_chat_model(self, model_name: str | None = None) -> ChatOpenAI:
        return ChatOpenAI(
            api_key=self.api_key,
            model=model_name or self.resolve_model(),
            base_url=self.base_url,
            temperature=0.2,
            timeout=60,
            max_retries=1,
            default_headers={
                "HTTP-Referer": self.site_url,
                "X-OpenRouter-Title": self.app_name,
            },
        )

    def get_structured_model(
        self,
        schema: Type[BaseModel],
        model_name: str | None = None,
    ) -> ChatOpenAI:
        return self.get_chat_model(model_name=model_name).with_structured_output(schema)

    def invoke_structured_with_fallback(
        self,
        prompt: str,
        schema: Type[BaseModel],
    ) -> BaseModel:
        last_error: Exception | None = None
        for model_name in self.candidate_models():
            try:
                return self.get_structured_model(schema, model_name=model_name).invoke(prompt)
            except (RateLimitError, APIConnectionError, APIError) as exc:
                last_error = exc
                continue

        if last_error is not None:
            raise UpstreamLLMError(
                "OpenRouter request failed across all configured models. "
                "The primary free model may be rate-limited or temporarily unavailable."
            ) from last_error

        raise UpstreamLLMError("No OpenRouter model candidates are configured.")

    def invoke_chat_with_fallback(self, prompt: str) -> str:
        last_error: Exception | None = None
        for model_name in self.candidate_models():
            try:
                response = self.get_chat_model(model_name=model_name).invoke(prompt)
                content = response.content
                if isinstance(content, str):
                    return content
                if isinstance(content, list):
                    text_parts = [
                        part.get("text", "")
                        for part in content
                        if isinstance(part, dict) and part.get("type") == "text"
                    ]
                    return " ".join(part for part in text_parts if part).strip()
                return str(content)
            except (RateLimitError, APIConnectionError, APIError) as exc:
                last_error = exc
                continue

        if last_error is not None:
            raise UpstreamLLMError(
                "OpenRouter request failed across all configured models. "
                "The primary free model may be rate-limited or temporarily unavailable."
            ) from last_error

        raise UpstreamLLMError("No OpenRouter model candidates are configured.")
