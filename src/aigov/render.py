"""Markdown output: system cards, review checklists, risk tables, summaries."""

from __future__ import annotations

import json

from .checks import Summary
from .model import INTAKE_QUESTIONS, Inventory, Risk, System, Tier
from .tiering import assign_tier

_BASE_CHECKS = [
    "Purpose and intended users are written down",
    "An accountable owner is named",
    "Vendor terms reviewed for data use and retention",
]
_TIER_CHECKS: dict[Tier, list[str]] = {
    Tier.MINIMAL: [],
    Tier.LIMITED: [
        "People are told when they are interacting with AI",
        "AI-generated content is labelled where it is shared outward",
        "A route exists for users to report problems",
    ],
    Tier.HIGH: [
        "People are told when they are interacting with AI",
        "Risk assessment completed and residual risks accepted by the owner",
        "Human oversight: who can intervene, how, and with what authority",
        "Performance tested on representative data, including edge cases",
        "Testing checks for unequal error rates across affected groups",
        "Logs retained sufficient to reconstruct individual outcomes",
        "Fallback procedure if the system is withdrawn",
        "Affected people can contest an outcome and reach a human",
        "Re-review scheduled within six months",
    ],
    Tier.PROHIBITED: ["Do not deploy. Escalate to the board."],
}


def _bullets(items: list[str], empty: str = "_None recorded._") -> list[str]:
    return [f"- {i}" for i in items] if items else [empty]


def risk_table(risks: list[Risk]) -> list[str]:
    if not risks:
        return ["_No risks recorded._"]
    lines = ["| ID | Risk | Inherent | Residual | Rating | Owner |", "|---|---|---|---|---|---|"]
    for r in risks:
        lines.append(f"| {r.id} | {r.title} | {r.inherent} | {r.residual} | {r.rating} | {r.owner or '—'} |")
    return lines


def system_card(inv: Inventory, s: System) -> str:
    t = assign_tier(s)
    last = inv.last_review(s.id)
    out = [
        f"# System card — {s.name} ({s.id})",
        "",
        f"**Tier:** {t.tier.value}{' (override)' if t.overridden else ''}  ",
        f"**Lifecycle:** {s.lifecycle.value}  ",
        f"**Owner:** {s.owner or '—'}  ",
        f"**Model / provenance:** {s.model or '—'} ({s.provenance.value})"
        + (f", vendor {s.vendor}" if s.vendor else ""),
        "",
        "## Purpose",
        s.purpose or "_Not described._",
        "",
        "## Users and affected people",
        "**Users:** " + (", ".join(s.users) or "—"),
        "",
        "**Affected:** " + (", ".join(s.affected) or "—"),
        "",
        "## Data sources",
        *_bullets(s.data_sources),
        "",
        "## Human oversight",
        s.oversight or "_Not described._",
        "",
        "## Known limitations",
        *_bullets(s.limitations),
        "",
        "## Why this tier",
        *_bullets(t.reasons),
        "",
        "## Risks",
        *risk_table(inv.risks_for(s.id)),
        "",
        "## Last review",
        (
            f"{last.date} by {last.reviewer} — {last.outcome}" + (f". {last.notes}" if last.notes else "")
            if last
            else "_Never reviewed._"
        ),
        "",
    ]
    return "\n".join(out)


def checklist(s: System) -> str:
    t = assign_tier(s)
    items = _BASE_CHECKS + _TIER_CHECKS[t.tier]
    if s.intake.get("personal_data"):
        items.append("Lawful basis and data-protection impact considered for personal data")
    if s.intake.get("vulnerable_groups"):
        items.append("Safeguards for vulnerable people agreed with a safeguarding lead")
    lines = [f"# Review checklist — {s.name} ({t.tier.value} tier)", ""]
    lines += [f"- [ ] {i}" for i in dict.fromkeys(items)]
    if t.unanswered:
        lines += ["", "## Intake questions still to answer", ""]
        lines += [f"- [ ] {INTAKE_QUESTIONS[k]}" for k in t.unanswered]
    return "\n".join(lines) + "\n"


def summary_markdown(inv: Inventory, summ: Summary) -> str:
    lines = [f"# AI governance summary — {summ.as_of}", "", "| Tier | Systems |", "|---|---|"]
    for tier in Tier:
        lines.append(f"| {tier.value} | {summ.by_tier.get(tier.value, 0)} |")
    life = ", ".join(f"{k} {v}" for k, v in sorted(summ.by_lifecycle.items()))
    lines += [
        "",
        f"Systems in inventory: {len(inv.systems)} ({life})",
        "",
    ]
    lines += ["## Findings", ""]
    if not summ.findings:
        lines.append("No findings.")
    for f in sorted(summ.findings, key=lambda f: ({"error": 0, "warning": 1}.get(f.level, 2), f.code)):
        lines.append(f"- **{f.level.upper()} {f.code}** `{f.subject}` — {f.message}")
    return "\n".join(lines) + "\n"


def summary_json(summ: Summary) -> str:
    return json.dumps(
        {
            "as_of": summ.as_of.isoformat(),
            "by_tier": summ.by_tier,
            "by_lifecycle": summ.by_lifecycle,
            "findings": [f.__dict__ for f in summ.findings],
        },
        indent=2,
    )
