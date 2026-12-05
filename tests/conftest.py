from datetime import date

import pytest

from ekpi.config import DEFAULT_DOCS_DIR, load_kpis
from ekpi.documents import chunk, load_month
from ekpi.providers import Extraction, ProviderError, ProviderUnavailable
from ekpi.retrieval import BM25

MONTH = "2026-10"
TODAY = date(2026, 11, 2)


@pytest.fixture(autouse=True)
def no_api_keys(monkeypatch):
    """Tests never call a real API, even if the developer has keys in the environment."""
    for var in ("OPENAI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def kpis():
    return {k.id: k for k in load_kpis()}


@pytest.fixture
def docs():
    return {d.id: d for d in load_month(DEFAULT_DOCS_DIR, MONTH)}


@pytest.fixture
def index(docs):
    return BM25([c for d in docs.values() for c in chunk(d)])


class FakeProvider:
    """Returns a fixed extraction, or raises, so the cascade can be tested without a network."""

    def __init__(self, name, extraction=None, error=None, retires_on=None):
        self.name = name
        self.model = f"{name}-model"
        self.retires_on = retires_on
        self.extraction = extraction
        self.error = error
        self.calls = 0

    def extract(self, kpi, chunks):
        self.calls += 1
        if self.error:
            raise self.error
        return self.extraction


@pytest.fixture
def fake():
    return FakeProvider


__all__ = ["Extraction", "ProviderError", "ProviderUnavailable", "MONTH", "TODAY"]
