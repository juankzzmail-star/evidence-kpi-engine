from datetime import date

from conftest import MONTH, TODAY
from ekpi.config import DEFAULT_DOCS_DIR, load_kpis
from ekpi.engine import INSUFFICIENT, OK, UNAVAILABLE, compute_month, evaluate_kpi
from ekpi.providers import Extraction, ProviderError, ProviderUnavailable, RulesProvider

EXPECTED = {
    "revenue_invoiced": 48250,
    "new_clients": 6,
    "workshops_delivered": 14,
    "total_attendance": 1240,
    "videos_published": 9,
    "volunteer_hours": 312,
    "grant_applications": 3,
}


def test_full_month_offline_matches_the_documents():
    results = {r.kpi_id: r for r in compute_month(MONTH, load_kpis(), [RulesProvider()], DEFAULT_DOCS_DIR, TODAY)}
    for kpi_id, value in EXPECTED.items():
        assert results[kpi_id].status == OK, kpi_id
        assert results[kpi_id].value == value, kpi_id
        assert results[kpi_id].evidence.quote


def test_every_ok_value_points_to_real_characters_in_its_source(docs):
    for r in compute_month(MONTH, load_kpis(), [RulesProvider()], DEFAULT_DOCS_DIR, TODAY):
        if r.status == OK:
            text = docs[r.evidence.doc_id].text
            assert text[r.evidence.start : r.evidence.end] == r.evidence.quote


def test_missing_evidence_is_reported_not_invented():
    results = {r.kpi_id: r for r in compute_month(MONTH, load_kpis(), [RulesProvider()], DEFAULT_DOCS_DIR, TODAY)}
    watch = results["avg_watch_time"]
    assert watch.status == INSUFFICIENT
    assert watch.value is None
    assert watch.evidence is None


def test_target_is_not_taken_as_actual_revenue():
    results = {r.kpi_id: r for r in compute_month(MONTH, load_kpis(), [RulesProvider()], DEFAULT_DOCS_DIR, TODAY)}
    assert results["revenue_invoiced"].value != 60000


def test_cascade_falls_through_errors_and_missing_keys(kpis, docs, index, fake):
    down = fake("primary", error=ProviderError("timeout"))
    no_key = fake("secondary", error=ProviderUnavailable("KEY not set"))
    result = evaluate_kpi(kpis["videos_published"], MONTH, docs, index, [down, no_key, RulesProvider()], TODAY)
    assert result.status == OK
    assert result.provider == "rules"
    assert [a.outcome for a in result.attempts] == ["error", "not_configured", "answered"]


def test_hallucinated_value_is_rejected_and_the_next_provider_answers(kpis, docs, index, fake):
    liar = fake("liar", Extraction(value=50000, quote="Revenue was USD 50,000", doc_id="finance_summary.md"))
    result = evaluate_kpi(kpis["revenue_invoiced"], MONTH, docs, index, [liar, RulesProvider()], TODAY)
    assert result.status == OK
    assert result.value == 48250
    assert result.attempts[0].outcome == "rejected_ungrounded"


def test_real_quote_with_wrong_number_is_rejected(kpis, docs, index, fake):
    quote = "Total invoiced revenue for October: USD 48,250"
    wrong = fake("wrong", Extraction(value=60000, quote=quote, doc_id="finance_summary.md"))
    result = evaluate_kpi(kpis["revenue_invoiced"], MONTH, docs, index, [wrong], TODAY)
    assert result.status == INSUFFICIENT
    assert result.value is None


def test_citing_a_document_that_does_not_exist_is_rejected(kpis, docs, index, fake):
    ghost = fake("ghost", Extraction(value=6, quote="We signed 6 new clients", doc_id="invented.md"))
    result = evaluate_kpi(kpis["new_clients"], MONTH, docs, index, [ghost], TODAY)
    assert result.status == INSUFFICIENT


def test_no_provider_answers_means_unavailable(kpis, docs, index, fake):
    result = evaluate_kpi(kpis["new_clients"], MONTH, docs, index, [fake("a", error=ProviderError("500"))], TODAY)
    assert result.status == UNAVAILABLE
    assert result.value is None


def test_retired_model_is_skipped_without_being_called(kpis, docs, index, fake):
    old = fake("old", Extraction(value=6, quote="signed 6 new clients", doc_id="sales_meeting_minutes.md"),
               retires_on=date(2026, 11, 1))
    result = evaluate_kpi(kpis["new_clients"], MONTH, docs, index, [old, RulesProvider()], TODAY)
    assert old.calls == 0
    assert result.attempts[0].outcome == "retired"
    assert result.provider == "rules"
