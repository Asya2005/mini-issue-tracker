"""Провайдери тексту для FR-08 (ЛР4).

Провайдер отримує лише готовий текст запиту й повертає текст відповіді. Він не читає файли,
не виконує SQL і не змінює заявки — це залишається в застосунку (docs/architecture.md, ADR-02).
"""

from collections import deque
from typing import Protocol

import httpx


class ProviderUnavailable(Exception):
    """Сервіс моделі недоступний (мережа, HTTP-помилка) → error_code=unavailable."""


class TextProvider(Protocol):
    def generate(self, prompt: str) -> str: ...


class MockLLM:
    """Тестовий двійник: черга заданих відповідей або винятків, журнал отриманих запитів."""

    source = "mock"

    def __init__(self, *responses):
        self.responses = deque(responses)
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self.responses:
            raise AssertionError("Незапланований виклик провайдера")
        response = self.responses.popleft()
        if isinstance(response, Exception):
            raise response
        return response


class OllamaProvider:
    """Необов'язковий адаптер локальної Ollama (/api/generate, stream=false, format=JSON Schema).

    У ЛР4 реальна модель не запускалась; адаптер перевірено тестами з httpx.MockTransport.
    Автоматичних повторів немає; тайм-аут 8 с на виклик.
    """

    source = "llm"
    supports_schema = True

    def __init__(self, base_url: str, model: str, timeout: float = 8.0,
                 client: httpx.Client | None = None):
        if not base_url.startswith(("http://", "https://")):
            raise ValueError("base_url must start with http:// or https://")
        self.url = base_url.rstrip("/") + "/api/generate"
        self.model = model
        self.client = client or httpx.Client(timeout=timeout)

    def generate(self, prompt: str, schema: dict | None = None) -> str:
        payload = {"model": self.model, "prompt": prompt, "stream": False,
                   "options": {"temperature": 0}}
        if schema is not None:
            payload["format"] = schema
        try:
            response = self.client.post(self.url, json=payload)
        except httpx.TimeoutException as exc:
            raise TimeoutError(str(exc)) from exc
        except httpx.TransportError as exc:
            raise ProviderUnavailable(str(exc)) from exc
        if response.status_code != 200:
            raise ProviderUnavailable(f"HTTP {response.status_code}")
        try:
            text = response.json()["response"]
        except (ValueError, KeyError, TypeError) as exc:
            raise ProviderUnavailable("unexpected response envelope") from exc
        if not isinstance(text, str):
            raise ProviderUnavailable("unexpected response envelope")
        return text
