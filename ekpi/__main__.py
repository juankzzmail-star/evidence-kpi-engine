"""Command line: python -m ekpi report 2026-10 | check-models | serve"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import models_watch
from .config import DEFAULT_DOCS_DIR, load_kpis, load_provider_specs
from .engine import OK, compute_month
from .providers import build_providers
from .report import display_number, render_html


def cmd_report(args: argparse.Namespace) -> int:
    results = compute_month(args.month, load_kpis(), build_providers(load_provider_specs()), Path(args.docs))
    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2))
    else:
        for r in results:
            if r.status == OK:
                print(f"[ok]  {r.area:<12} {r.name:<30} {display_number(r.value):>8} {r.unit:<12} <- {r.evidence.doc_id} ({r.provider})")
            else:
                print(f"[--]  {r.area:<12} {r.name:<30} {'':>8} {r.status}")
    if args.html:
        Path(args.html).parent.mkdir(parents=True, exist_ok=True)
        Path(args.html).write_text(render_html(results), encoding="utf-8")
        print(f"\nHTML report written to {args.html}")
    return 0


def cmd_check_models(_: argparse.Namespace) -> int:
    statuses = models_watch.check(load_provider_specs(), date.today())
    for s in statuses:
        print(f"[{s.level:<7}] {s.provider:<11} {s.model:<36} {s.message}")
    return 1 if any(s.level == "retired" for s in statuses) else 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("ekpi.api:app", host=args.host, port=args.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ekpi", description="Evidence-backed KPI engine")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("report", help="compute a month of KPIs")
    p.add_argument("month", help="YYYY-MM")
    p.add_argument("--docs", default=str(DEFAULT_DOCS_DIR))
    p.add_argument("--json", action="store_true")
    p.add_argument("--html", help="write an HTML report to this path")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("check-models", help="warn about retiring models")
    p.set_defaults(func=cmd_check_models)

    p = sub.add_parser("serve", help="run the HTTP API")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(func=cmd_serve)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
