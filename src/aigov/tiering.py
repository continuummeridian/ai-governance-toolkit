"""Rule-based triage of AI systems into risk tiers.

The rules are intentionally simple and transparent: each one that fires adds a
human-readable reason, and the highest tier wins. Organisations should adapt
them to their own context; they are a starting point, not a legal test.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from .model import INTAKE_QUESTIONS, System, Tier

Rule = tuple[Tier, str, Callable[[dict[str, bool]], bool]]


def _yes(*keys: str) -> Callable[[dict[str, bool]], bool]:
    return lambda a: all(a.get(k, False) for k in keys)


RULES: list[Rule] = [
    (Tier.PROHIBITED, "designed to manipulate or exploit people", _yes("manipulative_or_exploitative")),
    (Tier.PROHIBITED, "general social scoring of individuals", _yes("social_scoring")),
    (
        Tier.HIGH,
        "shapes decisions with significant effects on individuals",
        _yes("decisions_about_people", "significant_effect"),
    ),
    (Tier.HIGH, "safety component of a physical asset or infrastructure", _yes("safety_component")),
    (Tier.HIGH, "biometric identification or categorisation", _yes("biometric")),
    (
        Tier.HIGH,
        "acts autonomously on people or assets without per-action approval",
        lambda a: a.get("autonomous_action", False)
        and not a.get("human_in_loop", False)
        and (a.get("decisions_about_people", False) or a.get("safety_component", False)),
    ),
    (
        Tier.LIMITED,
        "decisions about people, with a competent human reviewing outputs",
        lambda a: a.get("decisions_about_people", False) and not a.get("significant_effect", False),
    ),
    (Tier.LIMITED, "public-facing: users must know they are dealing with AI", _yes("interacts_with_public")),
    (Tier.LIMITED, "generated content may need labelling", _yes("generates_content")),
    (
        Tier.LIMITED,
        "affects vulnerable people",
        lambda a: a.get("vulnerable_groups", False) and a.get("interacts_with_public", False),
    ),
]


@dataclass
class TierResult:
    system: str
    tier: Tier
    reasons: list[str] = field(default_factory=list)
    overridden: bool = False
    unanswered: list[str] = field(default_factory=list)


def assign_tier(system: System) -> TierResult:
    answers = system.intake
    tier = Tier.MINIMAL
    reasons: list[str] = []
    for rule_tier, reason, test in RULES:
        if test(answers):
            reasons.append(f"[{rule_tier.value}] {reason}")
            if rule_tier.rank > tier.rank:
                tier = rule_tier
    if not reasons:
        reasons.append("[minimal] no triggering characteristics")
    # A high-tier system serving vulnerable groups is noted even though tier is unchanged.
    if tier is Tier.HIGH and answers.get("vulnerable_groups"):
        reasons.append("[note] vulnerable people affected: apply enhanced testing")
    unanswered = [k for k in INTAKE_QUESTIONS if k not in answers]
    result = TierResult(system.id, tier, reasons, unanswered=unanswered)
    if system.tier_override is not None and system.tier_override is not tier:
        result.reasons.append(
            f"[override] {tier.value} → {system.tier_override.value}: {system.override_reason or 'no reason'}"
        )
        result.tier = system.tier_override
        result.overridden = True
    return result
