"""Extraction providers: any OpenAI-compatible chat API, plus an offline rules provider.

Every provider returns the same shape: a value (or None), the verbatim quote that supports it,
and the document it came from. The engine never trusts this answer until the guard checks it.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import date
from typing import Protocol

import httpx

from .config import KPI, ProviderSpec
from .documents import Chunk


class ProviderError(Exception):
    """The provider could not answer (network, HTTP error, malformed output)."""


class ProviderUnavailable(ProviderError):
    """The provider is not configured (for example, its API key is missing)."""


@dataclass(frozen=True)
class Extraction:
    value: float | None
    quote: str = ""
    doc_id: str = ""


class Provider(Protocol):
    name: str
    model: str
    retires_on: date | None

    def extract(self, kpi: KPI, chunks: list[Chunk]) -> Extraction: ...


def _parse_number(raw: object) -> float | None:
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    cleaned = re.sub(r"[^\d.\-]", "", str(raw))
    try:
        return float(cleaned)
    except ValueError as exc:
        raise ProviderError(f"value is not a number: {raw!r}") from exc


SYSTEM_PROMPT = """You extract one KPI value from an organization's documents.
Use ONLY the excerpts provided. Answer with JSON only:
{"value": number or null, "quote": "exact sentence copied from one excerpt", "doc_id": "excerpt document id"}
Rules:
- The quote must be copied character for character from an excerpt and must contain the number.
- If the excerpts do not state the value, answer {"value": null, "quote": "", "doc_id": ""}.
- Never estimate, round, or combine numbers from different sentences.
- Targets, plans and forecasts are not actual values."""


def build_user_prompt(kpi: KPI, chunks: list[Chunk]) -> str:
    excerpts = "\n\n".join(f"[doc_id: {c.doc_id}]\n{c.text}" for c in chunks)
    return f"KPI: {kpi.name} ({kpi.unit})\nQuestion: {kpi.question}\n\nExcerpts:\n{excerpts}"


class OpenAICompatibleProvider:
    """Works with OpenAI, Groq, OpenRouter and any other /chat/completions endpoint."""

    def __init__(self, spec: ProviderSpec, client: httpx.Client | None = None, timeout: float = 30.0):
        self.name = spec.name
        self.model = spec.model
        self.retires_on = spec.retires_on
        self.base_url = spec.base_url.rstrip("/")
        self.api_key_env = spec.api_key_env
        self._client = client or httpx.Client(timeout=timeout)

    def extract(self, kpi: KPI, chunks: list[Chunk]) -> Extraction:
        api_key = os.environ.get(self.api_key_env, "")
        if not api_key:
            raise ProviderUnavailable(f"{self.api_key_env} is not set")
        payload = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(kpi, chunks)},
            ],
        }
        try:
            resp = self._client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {api_key}"},
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            data = json.loads(content)
        except (httpx.HTTPError, KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise ProviderError(f"{self.name}: {exc.__class__.__name__}: {exc}") from exc
        if not isinstance(data, dict):
            raise ProviderError(f"{self.name}: expected a JSON object")
        return Extraction(
            value=_parse_number(data.get("value")),
            quote=str(data.get("quote") or ""),
            doc_id=str(data.get("doc_id") or ""),
        )


class RulesProvider:
    """Offline extraction with one regex per KPI. Lets the demo and the tests run with no API keys."""

    name = "rules"
    model = "regex"
    retires_on = None

    def extract(self, kpi: KPI, chunks: list[Chunk]) -> Extraction:
        if not kpi.pattern:
            return Extraction(value=None)
        for c in chunks:
            match = re.search(kpi.pattern, c.text)
            if match:
                return Extraction(
                    value=_parse_number(match.group(1)),
                    quote=match.group(0),
                    doc_id=c.doc_id,
                )
        return Extraction(value=None)


def build_providers(specs: list[ProviderSpec]) -> list[Provider]:
    providers: list[Provider] = []
    for spec in specs:
        if spec.kind == "openai_compatible":
            providers.append(OpenAICompatibleProvider(spec))
        elif spec.kind == "rules":
            providers.append(RulesProvider())
        else:
            raise ValueError(f"unknown provider kind: {spec.kind}")
    return providers
