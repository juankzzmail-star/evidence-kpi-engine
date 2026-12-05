"""Render a month of KPI results as a single self-contained HTML page."""

from __future__ import annotations

from datetime import datetime
from html import escape
from itertools import groupby

from .engine import INSUFFICIENT, OK, KPIResult


def display_number(value: float) -> str:
    return f"{int(value):,}" if float(value).is_integer() else f"{value:,}"


_STATUS_LABEL = {
    OK: ("Backed by evidence", "ok"),
    INSUFFICIENT: ("Insufficient evidence", "warn"),
}

_CSS = """
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1f2328}
main{max-width:980px;margin:0 auto;padding:32px 24px}
h1{font-size:24px;margin:0 0 4px}.sub{color:#59636e;margin:0 0 24px}
h2{font-size:15px;text-transform:uppercase;letter-spacing:.06em;color:#59636e;margin:28px 0 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(440px,1fr));gap:12px}
.card{background:#fff;border:1px solid #d1d9e0;border-radius:8px;padding:16px}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.name{font-weight:600}.value{font-size:26px;font-weight:700;margin:6px 0}
.unit{font-size:14px;font-weight:400;color:#59636e;margin-left:4px}
.badge{font-size:12px;padding:2px 8px;border-radius:999px;white-space:nowrap}
.badge.ok{background:#dafbe1;color:#116329}.badge.warn{background:#fff8c5;color:#7d4e00}
.badge.bad{background:#ffebe9;color:#a40e26}
blockquote{margin:8px 0 0;padding:8px 12px;background:#f6f8fa;border-left:3px solid #0969da;font-size:14px}
.src{font-size:12px;color:#59636e;margin-top:6px}.none{color:#59636e;font-size:14px}
footer{margin-top:32px;font-size:12px;color:#59636e}
"""


def render_html(results: list[KPIResult], org: str = "Riverbend Arts Collective") -> str:
    month = results[0].month if results else ""
    backed = sum(r.status == OK for r in results)
    sections = []
    for area, items in groupby(sorted(results, key=lambda r: r.area), key=lambda r: r.area):
        cards = []
        for r in items:
            label, cls = _STATUS_LABEL.get(r.status, ("No provider answered", "bad"))
            if r.status == OK and r.evidence:
                body = (
                    f'<div class="value">{escape(display_number(r.value))}<span class="unit">{escape(r.unit)}</span></div>'
                    f"<blockquote>{escape(r.evidence.quote)}</blockquote>"
                    f'<div class="src">Source: {escape(r.evidence.doc_id)}'
                    + (f", characters {r.evidence.start}-{r.evidence.end}" if r.evidence.start is not None else "")
                    + f" · extracted by {escape(r.provider or '')}</div>"
                )
            else:
                body = '<div class="value">—</div><div class="none">No value is shown because no document backs one.</div>'
            cards.append(
                f'<div class="card"><div class="top"><span class="name">{escape(r.name)}</span>'
                f'<span class="badge {cls}">{label}</span></div>{body}</div>'
            )
        sections.append(f'<h2>{escape(area)}</h2><div class="grid">{"".join(cards)}</div>')

    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>KPIs {escape(month)} · {escape(org)}</title><style>{_CSS}</style></head><body><main>"
        f"<h1>{escape(org)} · KPIs for {escape(month)}</h1>"
        f'<p class="sub">{backed} of {len(results)} KPIs backed by a quote from the source documents. Demo data, fictional organization.</p>'
        + "".join(sections)
        + f"<footer>Generated {datetime.now():%Y-%m-%d %H:%M} by evidence-kpi-engine.</footer></main></body></html>"
    )
