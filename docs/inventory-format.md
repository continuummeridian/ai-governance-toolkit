# Inventory format

An inventory is a directory of YAML files with any of three top-level lists:
`systems`, `risks`, `reviews`. See `examples/inventory/` for a full example.

## systems

| Field | Notes |
|---|---|
| `id`, `name` | required |
| `purpose`, `owner` | missing owner is an error (`AIG201`) |
| `lifecycle` | `proposed`, `pilot`, `production`, `retired` (retired systems are skipped by checks) |
| `provenance` | `in-house`, `fine-tuned`, `third-party-api`, `embedded-vendor`, `open-weights` |
| `model`, `vendor` | free text |
| `data_sources`, `users`, `affected`, `limitations`, `tags` | lists |
| `oversight` | how a person can monitor and intervene — required for high tier |
| `intake` | map of question id → true/false; see below |
| `tier_override`, `override_reason` | optional |

### Intake questions

`manipulative_or_exploitative`, `social_scoring`, `decisions_about_people`,
`significant_effect`, `safety_component`, `biometric`, `vulnerable_groups`,
`autonomous_action`, `interacts_with_public`, `generates_content`,
`personal_data`, `human_in_loop`. Unanswered questions are listed on the
checklist and raise `AIG203`.

## risks

`id`, `system`, `title`, `likelihood` (1–5), `impact` (1–5) are required.
Optional: `residual_likelihood`, `residual_impact`, `mitigations`, `owner`,
`category`. Residual score bands: ≥15 severe, ≥9 high, ≥4 medium, else low.

## reviews

`system`, `date` required; `reviewer`, `outcome`
(`approved` | `approved-with-conditions` | `rejected`), `notes`.

## Finding codes

| Code | Level | Meaning |
|---|---|---|
| AIG100 | error | duplicate system id |
| AIG101–104 | error/warning | dangling references, residual > inherent, future-dated review |
| AIG201–204 | error/warning | owner, purpose, intake completeness, override reason |
| AIG301 | error | prohibited-tier system in pilot or production |
| AIG302–305 | error/warning | high-tier documentation; personal data without sources |
| AIG401–402 | error/warning | severe residual risk; high risk without mitigations |
| AIG501–503 | error/warning | never reviewed; last review rejected; review overdue |
