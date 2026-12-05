"""HTTP API: GET /kpis/{month} returns every KPI with its evidence, or says why it has none."""

from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from . import models_watch
from .config import DEFAULT_DOCS_DIR, load_kpis, load_provider_specs
from .engine import compute_month
from .providers import build_providers
from .report import render_html

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def create_app(docs_dir: Path | None = None) -> FastAPI:
    docs_dir = docs_dir or Path(os.environ.get("EKPI_DOCS_DIR", DEFAULT_DOCS_DIR))
    kpis = load_kpis()
    specs = load_provider_specs()
    providers = build_providers(specs)
    app = FastAPI(title="evidence-kpi-engine", version="0.1.0")

    def _compute(month: str):
        if not MONTH_RE.match(month):
            raise HTTPException(422, "month must look like YYYY-MM")
        try:
            return compute_month(month, kpis, providers, docs_dir)
        except FileNotFoundError:
            raise HTTPException(404, f"no documents for {month}") from None

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/models")
    def models() -> list[dict]:
        return [s.__dict__ for s in models_watch.check(specs, date.today())]

    @app.get("/kpis/{month}")
    def kpis_for_month(month: str) -> list[dict]:
        return [r.to_dict() for r in _compute(month)]

    @app.get("/kpis/{month}/report", response_class=HTMLResponse)
    def report(month: str) -> str:
        return render_html(_compute(month))

    return app


app = create_app()
