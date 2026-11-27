from dataclasses import dataclass
import json
from typing import Any, Protocol

import httpx

from app.config import Settings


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
    """Provider-agnostic OpenAI-compatible HTTP client."""

    def __init__(self, *, api_key: str, model: str, base_url: str = "https://api.openai.com/v1") -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    async def run_with_tools(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMToolResponse:
        if not self.api_key:
            raise LLMError("LLM_API_KEY is not configured.")
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0.1,
        }
        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
            if resp.status_code >= 400:
                raise LLMError(f"LLM HTTP {resp.status_code}: {resp.text[:200]}")
            data = resp.json()
            msg = data["choices"][0]["message"]
            raw_calls = msg.get("tool_calls") or []
            parsed_calls: list[ToolCallRequest] = []
            for tc in raw_calls:
                args = json.loads(tc["function"].get("arguments") or "{}")
                parsed_calls.append(
                    ToolCallRequest(
                        id=tc["id"],
                        name=tc["function"]["name"],
                        arguments=args,
                    )
                )
            return LLMToolResponse(content=msg.get("content"), tool_calls=parsed_calls)
        except httpx.HTTPError as exc:
            raise LLMError(f"LLM network error ({type(exc).__name__}): {exc}") from exc
        except (KeyError, IndexError, json.JSONDecodeError) as exc:
            raise LLMError(f"Malformed LLM response: {exc}") from exc

    async def structured_output(
        self,
        *,
        messages: list[dict[str, Any]],
        json_schema: dict[str, Any],
    ) -> dict[str, Any]:
        if not self.api_key:
            raise LLMError("LLM_API_KEY is not configured.")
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
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
            if resp.status_code >= 400:
                raise LLMError(f"LLM HTTP {resp.status_code}: {resp.text[:200]}")
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)
        except httpx.HTTPError as exc:
            raise LLMError(f"LLM network error ({type(exc).__name__}): {exc}") from exc
        except (KeyError, IndexError, json.JSONDecodeError) as exc:
            raise LLMError(f"Malformed LLM structured output: {exc}") from exc


def get_llm_client(settings: Settings) -> LLMClient:
    return OpenAICompatibleLLMClient(
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
    )
