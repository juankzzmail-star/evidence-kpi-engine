import json

import httpx
import pytest

from ekpi.config import ProviderSpec
from ekpi.documents import Chunk
from ekpi.providers import OpenAICompatibleProvider, ProviderError, ProviderUnavailable

SPEC = ProviderSpec(name="test", kind="openai_compatible", base_url="https://llm.example/v1",
                    model="m", api_key_env="TEST_LLM_KEY")
CHUNKS = [Chunk("sales_meeting_minutes.md", 0, 40, "We signed 6 new clients in October.")]


def _provider(handler):
    return OpenAICompatibleProvider(SPEC, client=httpx.Client(transport=httpx.MockTransport(handler)))


def _reply(content: str):
    return lambda request: httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_missing_key_is_not_configured(kpis):
    with pytest.raises(ProviderUnavailable):
        _provider(_reply("{}")).extract(kpis["new_clients"], CHUNKS)


def test_parses_a_valid_answer_and_sends_the_excerpts(kpis, monkeypatch):
    monkeypatch.setenv("TEST_LLM_KEY", "k")
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        seen["auth"] = request.headers["authorization"]
        return _reply('{"value": "6", "quote": "We signed 6 new clients", "doc_id": "sales_meeting_minutes.md"}')(request)

    out = _provider(handler).extract(kpis["new_clients"], CHUNKS)
    assert out.value == 6 and out.doc_id == "sales_meeting_minutes.md"
    assert seen["auth"] == "Bearer k"
    assert "We signed 6 new clients" in seen["body"]["messages"][1]["content"]
    assert seen["body"]["temperature"] == 0


def test_null_value_means_no_evidence(kpis, monkeypatch):
    monkeypatch.setenv("TEST_LLM_KEY", "k")
    out = _provider(_reply('{"value": null, "quote": "", "doc_id": ""}')).extract(kpis["new_clients"], CHUNKS)
    assert out.value is None


@pytest.mark.parametrize("content", ["not json", "[1, 2]", '{"value": "six"}'])
def test_malformed_answers_raise(kpis, monkeypatch, content):
    monkeypatch.setenv("TEST_LLM_KEY", "k")
    with pytest.raises(ProviderError):
        _provider(_reply(content)).extract(kpis["new_clients"], CHUNKS)


def test_http_errors_raise(kpis, monkeypatch):
    monkeypatch.setenv("TEST_LLM_KEY", "k")
    with pytest.raises(ProviderError):
        _provider(lambda r: httpx.Response(503)).extract(kpis["new_clients"], CHUNKS)
