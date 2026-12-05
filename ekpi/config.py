"""Load KPI and provider definitions from TOML files."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_DIR = ROOT / "config"
DEFAULT_DOCS_DIR = ROOT / "data" / "docs"


@dataclass(frozen=True)
class KPI:
    id: str
    area: str
    name: str
    unit: str
    question: str
    keywords: tuple[str, ...]
    pattern: str = ""


@dataclass(frozen=True)
class ProviderSpec:
    name: str
    kind: str  # "openai_compatible" or "rules"
    base_url: str = ""
    model: str = ""
    api_key_env: str = ""
    retires_on: date | None = None
    extra: dict = field(default_factory=dict)


def _read(path: Path) -> dict:
    with path.open("rb") as fh:
        return tomllib.load(fh)


def load_kpis(path: Path | None = None) -> list[KPI]:
    data = _read(path or DEFAULT_CONFIG_DIR / "kpis.toml")
    kpis = []
    for item in data.get("kpi", []):
        kpis.append(
            KPI(
                id=item["id"],
                area=item["area"],
                name=item["name"],
                unit=item["unit"],
                question=item["question"],
                keywords=tuple(item.get("keywords", [])),
                pattern=item.get("pattern", ""),
            )
        )
    ids = [k.id for k in kpis]
    if len(ids) != len(set(ids)):
        raise ValueError("KPI ids must be unique")
    return kpis


def load_provider_specs(path: Path | None = None) -> list[ProviderSpec]:
    data = _read(path or DEFAULT_CONFIG_DIR / "providers.toml")
    specs = []
    for item in data.get("provider", []):
        raw_date = item.get("retires_on") or ""
        specs.append(
            ProviderSpec(
                name=item["name"],
                kind=item["kind"],
                base_url=item.get("base_url", ""),
                model=item.get("model", ""),
                api_key_env=item.get("api_key_env", ""),
                retires_on=date.fromisoformat(raw_date) if raw_date else None,
            )
        )
    return specs
