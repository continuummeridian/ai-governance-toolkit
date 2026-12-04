"""Command-line interface: ``aigov``."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from . import __version__
from .checks import check
from .loader import InventoryError, load_dir
from .render import checklist, risk_table, summary_json, summary_markdown, system_card
from .tiering import assign_tier


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aigov", description="AI system inventory, tiering and documentation.")
    p.add_argument("--version", action="version", version=f"ai-governance-toolkit {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="load the inventory and report problems")
    v.add_argument("path")
    v.add_argument("--as-of", type=date.fromisoformat)
    v.add_argument("--strict", action="store_true", help="fail on warnings as well as errors")

    t = sub.add_parser("tier", help="show the tier and reasons for every system")
    t.add_argument("path")

    for name, helptext in (("card", "Markdown system card"), ("checklist", "review checklist for the tier")):
        c = sub.add_parser(name, help=helptext)
        c.add_argument("path")
        c.add_argument("system")

    r = sub.add_parser("risks", help="list risks by residual score")
    r.add_argument("path")
    r.add_argument("--top", type=int, default=0)
    r.add_argument("--system")

    s = sub.add_parser("summary", help="tier counts and findings")
    s.add_argument("path")
    s.add_argument("--as-of", type=date.fromisoformat)
    s.add_argument("--format", choices=["md", "json"], default="md")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        inv, dupes = load_dir(args.path)
    except InventoryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.cmd in ("card", "checklist"):
        s = inv.systems.get(args.system)
        if s is None:
            print(f"error: no system {args.system}", file=sys.stderr)
            return 2
        print(system_card(inv, s) if args.cmd == "card" else checklist(s), end="")
        return 0

    if args.cmd == "tier":
        for s in sorted(inv.systems.values(), key=lambda s: s.id):
            t = assign_tier(s)
            print(f"{s.id:<10} {t.tier.value:<11} {s.name}")
            for reason in t.reasons:
                print(f"{'':<10} {reason}")
        return 0

    if args.cmd == "risks":
        risks = (
            inv.risks_for(args.system)
            if args.system
            else sorted(inv.risks, key=lambda r: (-r.residual, r.id))
        )
        if args.top:
            risks = risks[: args.top]
        print("\n".join(risk_table(risks)))
        return 0

    summ = check(inv, args.as_of, dupes)
    if args.cmd == "summary":
        print(summary_markdown(inv, summ) if args.format == "md" else summary_json(summ), end="")
        return 0

    # validate
    for f in summ.findings:
        print(f"{f.level.upper():<8}{f.code} [{f.subject}] {f.message}")
    n_err = len(summ.errors)
    n_warn = sum(1 for f in summ.findings if f.level == "warning")
    print(
        f"{len(inv.systems)} systems, {len(inv.risks)} risks, {len(inv.reviews)} reviews: "
        f"{n_err} error(s), {n_warn} warning(s)"
    )
    return 1 if n_err or (args.strict and n_warn) else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
