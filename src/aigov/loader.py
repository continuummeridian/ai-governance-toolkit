"""Load an inventory from a directory of YAML files."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import yaml

from .model import INTAKE_QUESTIONS, Inventory, Lifecycle, Provenance, Review, Risk, System, Tier


class InventoryError(ValueError):
    pass


def _enum(cls, value, where):
    try:
        return cls(value)
    except ValueError as exc:
        allowed = ", ".join(m.value for m in cls)
        raise InventoryError(f"{where}: {value!r} is not one of {allowed}") from exc


def _date(value, where) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise InventoryError(f"{where}: invalid date {value!r}") from exc


def _score(value, where) -> int:
    if not isinstance(value, int) or not 1 <= value <= 5:
        raise InventoryError(f"{where}: score must be an integer 1–5, got {value!r}")
    return value


def _list(value) -> list[str]:
    if value is None:
        return []
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


def merge(inv: Inventory, data: dict[str, Any], origin: str) -> list[str]:
    """Merge one parsed YAML document into ``inv``. Returns duplicate-id messages."""
    dupes: list[str] = []
    for i, s in enumerate(data.get("systems", []) or []):
        w = f"{origin}:systems[{i}]"
        if "id" not in s or "name" not in s:
            raise InventoryError(f"{w}: 'id' and 'name' are required")
        intake = s.get("intake", {}) or {}
        unknown = sorted(set(intake) - set(INTAKE_QUESTIONS))
        if unknown:
            raise InventoryError(f"{w}: unknown intake question(s): {', '.join(unknown)}")
        sysobj = System(
            id=str(s["id"]),
            name=str(s["name"]),
            purpose=str(s.get("purpose", "")).strip(),
            owner=str(s.get("owner", "")),
            lifecycle=_enum(Lifecycle, s.get("lifecycle", "proposed"), w),
            provenance=_enum(Provenance, s.get("provenance", "third-party-api"), w),
            model=str(s.get("model", "")),
            vendor=str(s.get("vendor", "")),
            data_sources=_list(s.get("data_sources")),
            users=_list(s.get("users")),
            affected=_list(s.get("affected")),
            oversight=str(s.get("oversight", "")).strip(),
            limitations=_list(s.get("limitations")),
            intake={k: bool(v) for k, v in intake.items()},
            tier_override=_enum(Tier, s["tier_override"], w) if s.get("tier_override") else None,
            override_reason=str(s.get("override_reason", "")),
            tags=_list(s.get("tags")),
        )
        if sysobj.id in inv.systems:
            dupes.append(f"duplicate system id {sysobj.id} ({w})")
        inv.systems[sysobj.id] = sysobj
    for i, r in enumerate(data.get("risks", []) or []):
        w = f"{origin}:risks[{i}]"
        try:
            inv.risks.append(
                Risk(
                    id=str(r["id"]),
                    system=str(r["system"]),
                    title=str(r["title"]),
                    likelihood=_score(r["likelihood"], w),
                    impact=_score(r["impact"], w),
                    mitigations=_list(r.get("mitigations")),
                    residual_likelihood=(
                        _score(r["residual_likelihood"], w) if "residual_likelihood" in r else None
                    ),
                    residual_impact=_score(r["residual_impact"], w) if "residual_impact" in r else None,
                    owner=str(r.get("owner", "")),
                    category=str(r.get("category", "")),
                )
            )
        except KeyError as exc:
            raise InventoryError(f"{w}: missing field {exc}") from exc
    for i, rv in enumerate(data.get("reviews", []) or []):
        w = f"{origin}:reviews[{i}]"
        outcome = str(rv.get("outcome", "approved"))
        if outcome not in {"approved", "approved-with-conditions", "rejected"}:
            raise InventoryError(f"{w}: unknown outcome {outcome!r}")
        inv.reviews.append(
            Review(
                system=str(rv["system"]),
                date=_date(rv["date"], w),
                reviewer=str(rv.get("reviewer", "")),
                outcome=outcome,
                notes=str(rv.get("notes", "")),
            )
        )
    return dupes


def load_dir(path: str | Path) -> tuple[Inventory, list[str]]:
    root = Path(path)
    if not root.exists():
        raise InventoryError(f"{root}: no such file or directory")
    files = [root] if root.is_file() else sorted([*root.rglob("*.yaml"), *root.rglob("*.yml")])
    inv = Inventory()
    dupes: list[str] = []
    for f in files:
        try:
            data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            raise InventoryError(f"{f}: {exc}") from exc
        if not isinstance(data, dict):
            raise InventoryError(f"{f}: top level must be a mapping")
        dupes += merge(inv, data, f.name)
    return inv, dupes
