# ai-governance-toolkit

Lightweight, file-based governance for teams that build or buy AI systems.

`aigov` keeps an **inventory of AI systems** as YAML, assigns each one a
**risk tier** from a short intake questionnaire, maintains a scored **risk
register**, and generates **system cards** and **review checklists** you can
put in front of a board, a client or an auditor.

It is deliberately small: no server, no database, no vendor lock-in. Everything
is plain text that diffs cleanly in Git.

> **Not legal advice.** The tiering rules are a practical triage aid written
> in our own words. They are informed by, but do not reproduce or replace,
> any law or standard. Map your obligations properly with a qualified adviser.

## Why

Most small organisations adopting AI have the same three questions:

1. *What AI are we actually using?* — an inventory.
2. *Which uses need real scrutiny?* — triage into tiers.
3. *Can we show we thought about it?* — cards, risks and sign-offs on file.

## Install

```bash
pip install -e ".[dev]"
```

## Quick start

```bash
aigov validate examples/inventory
aigov tier examples/inventory               # tier and reasons for every system
aigov card examples/inventory SYS-003       # Markdown system card
aigov checklist examples/inventory SYS-003  # review checklist for its tier
aigov risks examples/inventory --top 5      # highest residual risks
aigov summary examples/inventory --as-of 2026-12-01
```

## Concepts

| Concept      | What it is |
|--------------|------------|
| **System**   | One AI-enabled capability: purpose, owner, model provenance, data, users, human oversight. |
| **Intake**   | Yes/no answers about impact (decisions about people, safety, vulnerable groups, autonomy, …). |
| **Tier**     | `prohibited`, `high`, `limited`, `minimal` — derived from intake with written reasons. |
| **Risk**     | Likelihood × impact (1–5 each), inherent and residual after mitigations. |
| **Review**   | Dated sign-off; overdue reviews are flagged according to tier cadence. |

See [`docs/tiering.md`](docs/tiering.md), [`docs/inventory-format.md`](docs/inventory-format.md)
and [`docs/operating-model.md`](docs/operating-model.md).

## Licence

Apache 2.0 © Continuum Meridian Ventures Limited
