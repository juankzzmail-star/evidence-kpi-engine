from datetime import date

from fastapi.testclient import TestClient

from ekpi import models_watch
from ekpi.api import create_app
from ekpi.config import ProviderSpec
from ekpi.documents import Document, chunk

client = TestClient(create_app())


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_kpis_endpoint_returns_every_kpi_with_evidence_or_a_reason():
    data = client.get("/kpis/2026-10").json()
    assert len(data) == 8
    for item in data:
        if item["status"] == "ok":
            assert item["evidence"]["quote"] and item["value"] is not None
        else:
            assert item["value"] is None


def test_unknown_month_is_404_and_bad_format_is_422():
    assert client.get("/kpis/2031-01").status_code == 404
    assert client.get("/kpis/october").status_code == 422


def test_html_report_renders():
    html = client.get("/kpis/2026-10/report").text
    assert "Invoiced revenue" in html and "Insufficient evidence" in html


def test_retrieval_puts_the_revenue_paragraph_first(index):
    top = index.top("invoiced revenue total", k=1)[0]
    assert "48,250" in top.text


def test_chunk_offsets_point_back_to_the_text():
    doc = Document("x.md", "First paragraph.\n\nSecond one here.\n")
    for c in chunk(doc):
        assert doc.text[c.start : c.end] == c.text


def _spec(retires_on):
    return ProviderSpec(name="p", kind="openai_compatible", model="m", retires_on=retires_on)


def test_model_watch_levels():
    today = date(2026, 12, 1)
    levels = [s.level for s in models_watch.check(
        [_spec(None), _spec(date(2026, 12, 20)), _spec(date(2026, 11, 30)), _spec(date(2027, 6, 1))], today)]
    assert levels == ["ok", "warning", "retired", "ok"]
