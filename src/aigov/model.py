"""Data model for the AI system inventory."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum


class Tier(str, Enum):
    PROHIBITED = "prohibited"
    HIGH = "high"
    LIMITED = "limited"
    MINIMAL = "minimal"

    @property
    def rank(self) -> int:
        return {"prohibited": 3, "high": 2, "limited": 1, "minimal": 0}[self.value]

    @property
    def review_interval(self) -> timedelta | None:
        """How often a system in this tier should be re-reviewed."""
        days = {"high": 182, "limited": 365, "minimal": 730}.get(self.value)
        return timedelta(days=days) if days else None


class Lifecycle(str, Enum):
    PROPOSED = "proposed"
    PILOT = "pilot"
    PRODUCTION = "production"
    RETIRED = "retired"


class Provenance(str, Enum):
    IN_HOUSE = "in-house"
    FINE_TUNED = "fine-tuned"
    THIRD_PARTY_API = "third-party-api"
    EMBEDDED_VENDOR = "embedded-vendor"  # AI feature inside a bought product
    OPEN_WEIGHTS = "open-weights"


# Intake questions. Keys are stable identifiers used in YAML; text is shown in
# checklists and cards.
INTAKE_QUESTIONS: dict[str, str] = {
    "manipulative_or_exploitative": (
        "Is it designed to manipulate people against their interests or exploit vulnerabilities?"
    ),
    "social_scoring": "Does it score people's general trustworthiness for unrelated decisions?",
    "decisions_about_people": "Does it make or materially shape decisions about individuals?",
    "significant_effect": (
        "Could those decisions significantly affect someone's access to work, money, housing, "
        "education or services?"
    ),
    "safety_component": "Is it a safety component of a physical asset, product or infrastructure?",
    "biometric": "Does it identify or categorise people from biometric data?",
    "vulnerable_groups": "Are children or other vulnerable people among the affected?",
    "autonomous_action": "Can it take actions in the world without a human approving each one?",
    "interacts_with_public": "Do members of the public interact with it directly?",
    "generates_content": "Does it generate text, images, audio or video that others may see?",
    "personal_data": "Does it process personal data?",
    "human_in_loop": "Does a competent person review outputs before they take effect?",
}


@dataclass
class Risk:
    id: str
    system: str
    title: str
    likelihood: int  # 1–5
    impact: int  # 1–5
    mitigations: list[str] = field(default_factory=list)
    residual_likelihood: int | None = None
    residual_impact: int | None = None
    owner: str = ""
    category: str = ""

    @property
    def inherent(self) -> int:
        return self.likelihood * self.impact

    @property
    def residual(self) -> int:
        rl = self.residual_likelihood if self.residual_likelihood is not None else self.likelihood
        ri = self.residual_impact if self.residual_impact is not None else self.impact
        return rl * ri

    @property
    def rating(self) -> str:
        s = self.residual
        if s >= 15:
            return "severe"
        if s >= 9:
            return "high"
        if s >= 4:
            return "medium"
        return "low"


@dataclass
class Review:
    system: str
    date: date
    reviewer: str
    outcome: str = "approved"  # approved | approved-with-conditions | rejected
    notes: str = ""


@dataclass
class System:
    id: str
    name: str
    purpose: str = ""
    owner: str = ""
    lifecycle: Lifecycle = Lifecycle.PROPOSED
    provenance: Provenance = Provenance.THIRD_PARTY_API
    model: str = ""
    vendor: str = ""
    data_sources: list[str] = field(default_factory=list)
    users: list[str] = field(default_factory=list)
    affected: list[str] = field(default_factory=list)
    oversight: str = ""
    limitations: list[str] = field(default_factory=list)
    intake: dict[str, bool] = field(default_factory=dict)
    tier_override: Tier | None = None
    override_reason: str = ""
    tags: list[str] = field(default_factory=list)


@dataclass
class Inventory:
    systems: dict[str, System] = field(default_factory=dict)
    risks: list[Risk] = field(default_factory=list)
    reviews: list[Review] = field(default_factory=list)

    def risks_for(self, system_id: str) -> list[Risk]:
        return sorted((r for r in self.risks if r.system == system_id), key=lambda r: (-r.residual, r.id))

    def last_review(self, system_id: str) -> Review | None:
        rs = [r for r in self.reviews if r.system == system_id]
        return max(rs, key=lambda r: r.date, default=None)
