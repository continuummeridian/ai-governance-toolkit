"""Inventory validation and governance health checks."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .model import Inventory, Lifecycle, Tier
from .tiering import assign_tier


@dataclass(frozen=True)
class Finding:
    level: str  # error | warning | info
    code: str
    subject: str
    message: str


@dataclass
class Summary:
    as_of: date
    by_tier: dict[str, int] = field(default_factory=dict)
    by_lifecycle: dict[str, int] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "error"]


# Controls expected per tier; checked against the system record.
def check(inv: Inventory, as_of: date | None = None, duplicates: list[str] | None = None) -> Summary:
    as_of = as_of or date.today()
    out = Summary(as_of)
    add = out.findings.append
    for d in duplicates or []:
        add(Finding("error", "AIG100", "inventory", d))

    for r in inv.risks:
        if r.system not in inv.systems:
            add(Finding("error", "AIG101", r.id, f"risk refers to unknown system {r.system}"))
        if r.residual > r.inherent:
            add(Finding("warning", "AIG102", r.id, "residual score exceeds inherent score"))
    for rv in inv.reviews:
        if rv.system not in inv.systems:
            add(Finding("error", "AIG103", rv.system, "review refers to unknown system"))
        if rv.date > as_of:
            add(Finding("warning", "AIG104", rv.system, f"review dated in the future ({rv.date})"))

    for s in inv.systems.values():
        out.by_lifecycle[s.lifecycle.value] = out.by_lifecycle.get(s.lifecycle.value, 0) + 1
        if s.lifecycle is Lifecycle.RETIRED:
            continue
        t = assign_tier(s)
        out.by_tier[t.tier.value] = out.by_tier.get(t.tier.value, 0) + 1
        live = s.lifecycle in (Lifecycle.PILOT, Lifecycle.PRODUCTION)

        if not s.owner:
            add(Finding("error", "AIG201", s.id, "no accountable owner"))
        if not s.purpose:
            add(Finding("warning", "AIG202", s.id, "purpose not described"))
        if t.unanswered:
            add(Finding("warning", "AIG203", s.id, f"{len(t.unanswered)} intake question(s) unanswered"))
        if t.overridden and not s.override_reason:
            add(Finding("error", "AIG204", s.id, "tier override has no recorded reason"))

        if t.tier is Tier.PROHIBITED and live:
            add(Finding("error", "AIG301", s.id, "prohibited-tier system is in use"))
        if t.tier is Tier.HIGH:
            if not s.oversight:
                add(Finding("error", "AIG302", s.id, "high-tier system has no human-oversight description"))
            if not inv.risks_for(s.id):
                add(Finding("error", "AIG303", s.id, "high-tier system has no risks recorded"))
            if not s.limitations:
                add(Finding("warning", "AIG304", s.id, "known limitations not documented"))
        if s.intake.get("personal_data") and not s.data_sources:
            add(Finding("warning", "AIG305", s.id, "processes personal data but data sources not listed"))

        for r in inv.risks_for(s.id):
            if r.rating == "severe":
                add(Finding("error", "AIG401", r.id, f"severe residual risk ({r.residual}) on {s.id}"))
            if r.rating in ("severe", "high") and not r.mitigations:
                add(Finding("warning", "AIG402", r.id, "high risk with no mitigations"))

        if live:
            last = inv.last_review(s.id)
            interval = t.tier.review_interval
            if last is None:
                add(
                    Finding(
                        "error" if t.tier.rank >= 2 else "warning",
                        "AIG501",
                        s.id,
                        "in use but never reviewed",
                    )
                )
            elif last.outcome == "rejected":
                add(Finding("error", "AIG502", s.id, f"last review on {last.date} rejected the system"))
            elif interval and (as_of - last.date) > interval:
                add(
                    Finding(
                        "warning", "AIG503", s.id, f"review overdue (last {last.date}, {t.tier.value} tier)"
                    )
                )
    return out
