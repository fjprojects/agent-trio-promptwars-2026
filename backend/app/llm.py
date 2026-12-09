"""Thin OpenAI-compatible client. The API key never leaves the server."""
from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx


class LLMError(RuntimeError):
    """Raised when the model is unavailable or returns unusable output."""


def ai_enabled() -> bool:
    return bool(os.getenv("OPENAI_API_KEY", "").strip())


def _config() -> tuple[str, str, str, float]:
    key = os.getenv("OPENAI_API_KEY", "").strip()
    base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    try:
        timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "45"))
    except ValueError:
        timeout = 45.0
    if not key:
        raise LLMError("No API key configured")
    return key, base, model, timeout


def _extract_json(text: str) -> Any:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError(f"Model returned invalid JSON: {exc}") from exc
    raise LLMError("Model returned no JSON object")


async def json_completion(system: str, user: str, temperature: float = 0.4) -> dict:
    key, base, model, timeout = _config()
    payload = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(f"{base}/chat/completions", json=payload, headers=headers)
    except httpx.HTTPError as exc:
        raise LLMError(f"Model request failed: {exc}") from exc

    if response.status_code >= 400:
        detail = response.text[:300]
        raise LLMError(f"Model returned HTTP {response.status_code}: {detail}")

    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, ValueError) as exc:
        raise LLMError("Unexpected model response shape") from exc

    data = _extract_json(content)
    if not isinstance(data, dict):
        raise LLMError("Model did not return a JSON object")
    return data


def model_name() -> str:
    return os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
