"""Warn before a configured model is retired, and flag the ones already past their date."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from .config import ProviderSpec

WARN_DAYS = 30


@dataclass(frozen=True)
class ModelStatus:
    provider: str
    model: str
    level: str  # ok | warning | retired
    message: str


def check(specs: list[ProviderSpec], today: date, warn_days: int = WARN_DAYS) -> list[ModelStatus]:
    statuses = []
    for spec in specs:
        if spec.kind == "rules":
            continue
        if spec.retires_on is None:
            statuses.append(ModelStatus(spec.name, spec.model, "ok", "no retirement date announced"))
        elif spec.retires_on <= today:
            statuses.append(
                ModelStatus(spec.name, spec.model, "retired", f"retired on {spec.retires_on}; the cascade skips it")
            )
        elif spec.retires_on <= today + timedelta(days=warn_days):
            days = (spec.retires_on - today).days
            statuses.append(
                ModelStatus(spec.name, spec.model, "warning", f"retires on {spec.retires_on} ({days} days); plan a replacement")
            )
        else:
            statuses.append(ModelStatus(spec.name, spec.model, "ok", f"retires on {spec.retires_on}"))
    return statuses
