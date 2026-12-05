"""Compute a month of KPIs: retrieve, extract through the provider cascade, verify, report."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

from . import guard
from .config import KPI
from .documents import Document, chunk, load_month
from .providers import Provider, ProviderError, ProviderUnavailable
from .retrieval import BM25

OK = "ok"
INSUFFICIENT = "insufficient_evidence"  # nobody could back a value with a quote
UNAVAILABLE = "unavailable"  # no provider answered at all


@dataclass
class Evidence:
    doc_id: str
    quote: str
    start: int | None = None
    end: int | None = None


@dataclass
class Attempt:
    provider: str
    outcome: str  # answered | no_value | rejected_ungrounded | error | not_configured | retired
    detail: str = ""


@dataclass
class KPIResult:
    kpi_id: str
    area: str
    name: str
    unit: str
    month: str
    status: str
    value: float | None = None
    evidence: Evidence | None = None
    provider: str | None = None
    attempts: list[Attempt] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def evaluate_kpi(
    kpi: KPI,
    month: str,
    documents: dict[str, Document],
    index: BM25,
    providers: list[Provider],
    today: date,
    top_k: int = 4,
) -> KPIResult:
    query = " ".join([kpi.name, kpi.question, *kpi.keywords])
    candidates = index.top(query, k=top_k)
    result = KPIResult(kpi.id, kpi.area, kpi.name, kpi.unit, month, status=UNAVAILABLE)
    rejected = False

    for provider in providers:
        if provider.retires_on and provider.retires_on <= today:
            result.attempts.append(Attempt(provider.name, "retired", f"{provider.model} retired {provider.retires_on}"))
            continue
        try:
            extraction = provider.extract(kpi, candidates)
        except ProviderUnavailable as exc:
            result.attempts.append(Attempt(provider.name, "not_configured", str(exc)))
            continue
        except ProviderError as exc:
            result.attempts.append(Attempt(provider.name, "error", str(exc)))
            continue

        if extraction.value is None:
            result.attempts.append(Attempt(provider.name, "no_value"))
            result.status = INSUFFICIENT
            result.provider = provider.name
            return result

        doc = documents.get(extraction.doc_id)
        if doc is None or not guard.is_grounded(extraction.value, extraction.quote, doc.text):
            rejected = True
            result.attempts.append(
                Attempt(provider.name, "rejected_ungrounded", f"value {extraction.value} with quote {extraction.quote!r}")
            )
            continue

        span = guard.find_span(extraction.quote, doc.text)
        result.attempts.append(Attempt(provider.name, "answered"))
        result.status = OK
        result.value = extraction.value
        result.provider = provider.name
        result.evidence = Evidence(
            doc_id=doc.id,
            quote=extraction.quote,
            start=span[0] if span else None,
            end=span[1] if span else None,
        )
        return result

    if rejected:
        result.status = INSUFFICIENT
    return result


def compute_month(
    month: str,
    kpis: list[KPI],
    providers: list[Provider],
    docs_dir: Path,
    today: date | None = None,
) -> list[KPIResult]:
    docs = load_month(docs_dir, month)
    by_id = {d.id: d for d in docs}
    chunks = [c for d in docs for c in chunk(d)]
    index = BM25(chunks)
    today = today or date.today()
    return [evaluate_kpi(k, month, by_id, index, providers, today) for k in kpis]
