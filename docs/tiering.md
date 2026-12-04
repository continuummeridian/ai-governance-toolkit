# Tiering rules

`aigov` triages each system from its intake answers. Every rule that fires
adds a reason; the highest tier wins. Rules live in `src/aigov/tiering.py` as
plain data so you can read, test and change them.

| Tier         | Fires when |
|--------------|------------|
| `prohibited` | designed to manipulate or exploit people; general social scoring |
| `high`       | decisions about people *with significant effect*; safety component of an asset or infrastructure; biometric identification or categorisation; autonomous action on people or assets with no human approving each action |
| `limited`    | decisions about people without significant effect; public-facing; generates content others will see; affects vulnerable people via a public interface |
| `minimal`    | none of the above |

## Why these characteristics

They are the questions a careful board would ask first: *who could be hurt,
how badly, and would anyone notice in time?* Significant effects on people,
physical safety and identification are hard to reverse, so they lead to the
high tier. Transparency issues — people not realising they are talking to a
machine, or reading machine-written content — are real but more contained.

## Overrides

Set `tier_override` with an `override_reason` when context justifies a
different tier (e.g. an internal prototype using only synthetic data). The
override and its reason appear in the system card. An override without a
reason is an error (`AIG204`).

## Review cadence

| Tier    | Re-review at least every |
|---------|--------------------------|
| high    | 6 months |
| limited | 12 months |
| minimal | 24 months |

## Relationship to law and standards

Several jurisdictions and standards bodies use risk-based approaches to AI.
These rules borrow the *idea* of proportionate, risk-based scrutiny; they are
not a restatement of any of them and do not determine legal obligations.
