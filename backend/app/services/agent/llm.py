from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any, Protocol

import httpx

from app.config import Settings

# ---------------------------------------------------------------------------
# Provider catalogue
# ---------------------------------------------------------------------------

#: OpenAI-compatible base URLs for each named provider.
PROVIDER_BASE_URLS: dict[str, str] = {
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
    # generic / custom — user supplies LLM_BASE_URL explicitly
    "custom": "",
    "kiraai": "https://kiraai.vn/api/v1",
}

#: Extra headers required by specific providers.
PROVIDER_EXTRA_HEADERS: dict[str, dict[str, str]] = {
    # OpenRouter requires these for attribution & rate-limit tiers.
    "openrouter": {
        "HTTP-Referer": "https://override.local",
        "X-Title": "OVERRIDE Logistics",
    },
}


class LLMError(Exception):
    """Raised when an LLM provider call fails or times out."""


@dataclass(frozen=True)
class ToolCallRequest:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class LLMToolResponse:
    content: str | None
    tool_calls: list[ToolCallRequest]


class LLMClient(Protocol):
    async def run_with_tools(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMToolResponse: ...

    async def structured_output(
        self,
        *,
        messages: list[dict[str, Any]],
        json_schema: dict[str, Any],
    ) -> dict[str, Any]: ...


class OpenAICompatibleLLMClient:
    """
    Provider-agnostic OpenAI-compatible HTTP client.

    Supports:
      - openai          → api.openai.com
      - openrouter      → openrouter.ai  (adds HTTP-Referer / X-Title headers)
      - nvidia          → integrate.api.nvidia.com (NVIDIA build.nvidia.com)
      - kiraai / custom → arbitrary base_url
    """

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._extra_headers: dict[str, str] = extra_headers or {}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_headers(self) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        headers.update(self._extra_headers)
        return headers

    async def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        """POST to /chat/completions and return parsed JSON."""
        if not self.api_key:
            raise LLMError("LLM_API_KEY is not configured.")
        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._build_headers(),
                    json=payload,
                )
            if resp.status_code >= 400:
                raise LLMError(f"LLM HTTP {resp.status_code}: {resp.text[:300]}")
            return resp.json()  # type: ignore[return-value]
        except httpx.HTTPError as exc:
            raise LLMError(f"LLM network error ({type(exc).__name__}): {exc}") from exc

    # ------------------------------------------------------------------
    # Protocol implementation
    # ------------------------------------------------------------------

    async def run_with_tools(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMToolResponse:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0.1,
        }
        try:
            data = await self._post(payload)
            msg = data["choices"][0]["message"]
            raw_calls = msg.get("tool_calls") or []
            parsed_calls: list[ToolCallRequest] = [
                ToolCallRequest(
                    id=tc["id"],
                    name=tc["function"]["name"],
                    arguments=json.loads(tc["function"].get("arguments") or "{}"),
                )
                for tc in raw_calls
            ]
            return LLMToolResponse(content=msg.get("content"), tool_calls=parsed_calls)
        except (KeyError, IndexError, json.JSONDecodeError) as exc:
            raise LLMError(f"Malformed LLM response: {exc}") from exc

    async def structured_output(
        self,
        *,
        messages: list[dict[str, Any]],
        json_schema: dict[str, Any],
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "structured_response",
                    "strict": False,
                    "schema": json_schema,
                },
            },
            "temperature": 0.0,
        }
        try:
            data = await self._post(payload)
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)
        except (KeyError, IndexError, json.JSONDecodeError) as exc:
            raise LLMError(f"Malformed LLM structured output: {exc}") from exc


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def get_llm_client(settings: Settings) -> LLMClient:
    """
    Build an LLM client from settings.

    Provider Preference Order:
      1. NVIDIA build.nvidia.com (Primary) - Best for production workloads
      2. OpenRouter (Secondary) - Good fallback with multiple model options
      3. OpenAI (Fallback) - Reliable fallback option

    Provider resolution order:
      1. LLM_PROVIDER selects a named provider from PROVIDER_BASE_URLS.
      2. If LLM_BASE_URL is also set it *overrides* the provider default —
         useful for self-hosted or proxied endpoints.
      3. For "custom" / unknown providers, LLM_BASE_URL is required.

    Supported LLM_PROVIDER values:
      nvidia, openrouter, openai, kiraai, custom
    """
    provider = (settings.llm_provider or "openai").lower().strip()
    catalogue_url = PROVIDER_BASE_URLS.get(provider, "")
    # LLM_BASE_URL explicitly set → it always wins
    effective_url = settings.llm_base_url.strip() if settings.llm_base_url.strip() else catalogue_url
    if not effective_url:
        raise LLMError(
            f"Cannot resolve base URL for provider '{provider}'. "
            "Set LLM_BASE_URL explicitly."
        )
    extra_headers = PROVIDER_EXTRA_HEADERS.get(provider, {})
    return OpenAICompatibleLLMClient(
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=effective_url,
        extra_headers=extra_headers,
    )
