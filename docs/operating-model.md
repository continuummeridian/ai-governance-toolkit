# A minimal operating model

For an organisation of 5–50 people adopting AI tools.

**Roles**
- *System owner* — one named person per system, accountable for its use.
- *Reviewer* — a director or delegate who signs off tier and risks.
- *Everyone* — registers new AI use before relying on it for client work.

**Flow**
1. Anyone proposing an AI use adds a `proposed` entry and answers the intake.
2. `aigov tier` and `aigov checklist` tell the owner what is expected.
3. The owner records risks and mitigations; the reviewer signs off with a review entry.
4. CI runs `aigov validate --strict` on every change to the inventory.
5. Quarterly, the board reads `aigov summary`.

**Principles**
- Proportionate: minimal-tier tools should take ten minutes to register.
- Honest: record limitations you know about; partial mitigations are fine.
- Plain text: the inventory is reviewable in a pull request by non-specialists.
