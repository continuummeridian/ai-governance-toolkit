from datetime import date
from pathlib import Path

import pytest

from aigov import InventoryError, System, Tier, assign_tier, load_dir
from aigov.checks import check
from aigov.cli import main
from aigov.loader import merge
from aigov.model import INTAKE_QUESTIONS, Inventory, Risk
from aigov.render import checklist, summary_json, summary_markdown, system_card

EX = Path(__file__).resolve().parents[1] / "examples" / "inventory"
AS_OF = date(2026, 12, 1)


def all_no(**yes):
    answers = dict.fromkeys(INTAKE_QUESTIONS, False)
    answers.update(yes)
    return answers


@pytest.fixture(scope="module")
def inv():
    inventory, dupes = load_dir(EX)
    assert dupes == []
    return inventory


def codes(summary):
    return {(f.code, f.subject) for f in summary.findings}


# --- tiering -----------------------------------------------------------------


@pytest.mark.parametrize(
    "answers, expected",
    [
        (all_no(), Tier.MINIMAL),
        (all_no(generates_content=True), Tier.LIMITED),
        (all_no(interacts_with_public=True), Tier.LIMITED),
        (all_no(decisions_about_people=True, human_in_loop=True), Tier.LIMITED),
        (all_no(decisions_about_people=True, significant_effect=True), Tier.HIGH),
        (all_no(safety_component=True), Tier.HIGH),
        (all_no(biometric=True), Tier.HIGH),
        (all_no(autonomous_action=True, decisions_about_people=True), Tier.HIGH),
        (all_no(autonomous_action=True, decisions_about_people=True, human_in_loop=True), Tier.LIMITED),
        (all_no(social_scoring=True, generates_content=True), Tier.PROHIBITED),
        (all_no(manipulative_or_exploitative=True), Tier.PROHIBITED),
    ],
)
def test_tier_rules(answers, expected):
    assert assign_tier(System("S", "s", intake=answers)).tier is expected


def test_highest_tier_wins_and_all_reasons_kept():
    t = assign_tier(System("S", "s", intake=all_no(safety_component=True, generates_content=True)))
    assert t.tier is Tier.HIGH
    assert any("safety component" in r for r in t.reasons)
    assert any("labelling" in r for r in t.reasons)


def test_vulnerable_note_on_high_tier():
    t = assign_tier(System("S", "s", intake=all_no(biometric=True, vulnerable_groups=True)))
    assert any(r.startswith("[note]") for r in t.reasons)


def test_override_recorded():
    s = System("S", "s", intake=all_no(), tier_override=Tier.LIMITED, override_reason="board decision")
    t = assign_tier(s)
    assert t.tier is Tier.LIMITED and t.overridden
    assert "board decision" in t.reasons[-1]


def test_unanswered_listed():
    t = assign_tier(System("S", "s", intake={"biometric": False}))
    assert len(t.unanswered) == len(INTAKE_QUESTIONS) - 1


# --- risk scoring ------------------------------------------------------------


def test_risk_scores():
    r = Risk("R", "S", "t", likelihood=4, impact=5, residual_likelihood=2)
    assert (r.inherent, r.residual, r.rating) == (20, 10, "high")
    assert Risk("R", "S", "t", 1, 3).rating == "low"
    assert Risk("R", "S", "t", 5, 3).rating == "severe"


# --- loading -----------------------------------------------------------------


def test_example_loads(inv):
    assert len(inv.systems) == 6 and len(inv.risks) == 5 and len(inv.reviews) == 3
    assert [r.id for r in inv.risks_for("SYS-003")] == ["R-003-1", "R-003-2"]
    assert inv.last_review("SYS-003").outcome == "approved-with-conditions"


@pytest.mark.parametrize(
    "doc, message",
    [
        ({"systems": [{"id": "X"}]}, "required"),
        ({"systems": [{"id": "X", "name": "x", "intake": {"made_up": True}}]}, "unknown intake"),
        ({"systems": [{"id": "X", "name": "x", "lifecycle": "beta"}]}, "not one of"),
        ({"risks": [{"id": "R", "system": "X", "title": "t", "likelihood": 6, "impact": 1}]}, "1–5"),
        ({"risks": [{"id": "R", "system": "X", "likelihood": 1, "impact": 1}]}, "missing field"),
        ({"reviews": [{"system": "X", "date": "2026-13-01"}]}, "invalid date"),
        ({"reviews": [{"system": "X", "date": "2026-01-01", "outcome": "maybe"}]}, "unknown outcome"),
    ],
)
def test_loader_rejects_bad_input(doc, message):
    with pytest.raises(InventoryError, match=message):
        merge(Inventory(), doc, "t")


def test_duplicate_system_reported():
    inv = Inventory()
    d = merge(inv, {"systems": [{"id": "X", "name": "a"}, {"id": "X", "name": "b"}]}, "t")
    assert d and any(f.code == "AIG100" for f in check(inv, AS_OF, d).findings)


# --- checks ------------------------------------------------------------------


def test_example_findings(inv):
    s = check(inv, AS_OF)
    c = codes(s)
    assert ("AIG201", "SYS-004") in c
    assert ("AIG401", "R-004-1") in c
    assert ("AIG503", "SYS-001") in c  # limited tier, last review > 12 months
    assert ("AIG501", "SYS-002") in c  # pilot never reviewed
    assert not any(subj == "SYS-006" for _, subj in c)  # retired systems ignored
    assert not any(subj == "SYS-003" for _, subj in c)  # well-documented high-tier pilot
    assert s.by_tier == {"limited": 3, "high": 2}
    assert s.by_lifecycle["retired"] == 1


def test_high_tier_requirements():
    inv = Inventory()
    merge(
        inv,
        {
            "systems": [
                {
                    "id": "H",
                    "name": "h",
                    "owner": "o",
                    "lifecycle": "production",
                    "intake": all_no(biometric=True),
                }
            ]
        },
        "t",
    )
    c = codes(check(inv, AS_OF))
    assert {("AIG302", "H"), ("AIG303", "H"), ("AIG304", "H"), ("AIG501", "H")} <= c
    assert next(f for f in check(inv, AS_OF).findings if f.code == "AIG501").level == "error"


def test_prohibited_in_use_is_error():
    inv = Inventory()
    merge(
        inv,
        {
            "systems": [
                {
                    "id": "P",
                    "name": "p",
                    "owner": "o",
                    "lifecycle": "pilot",
                    "intake": all_no(social_scoring=True),
                }
            ]
        },
        "t",
    )
    assert ("AIG301", "P") in codes(check(inv, AS_OF))


def test_rejected_review_and_orphans():
    inv = Inventory()
    merge(
        inv,
        {
            "systems": [
                {
                    "id": "A",
                    "name": "a",
                    "owner": "o",
                    "purpose": "p",
                    "lifecycle": "production",
                    "intake": all_no(),
                }
            ],
            "reviews": [
                {"system": "A", "date": "2026-11-01", "outcome": "rejected"},
                {"system": "GHOST", "date": "2027-01-01"},
            ],
            "risks": [
                {
                    "id": "R",
                    "system": "GHOST",
                    "title": "t",
                    "likelihood": 1,
                    "impact": 1,
                    "residual_likelihood": 2,
                }
            ],
        },
        "t",
    )
    c = codes(check(inv, AS_OF))
    assert {("AIG502", "A"), ("AIG103", "GHOST"), ("AIG104", "GHOST"), ("AIG101", "R"), ("AIG102", "R")} <= c


# --- rendering and CLI -------------------------------------------------------


def test_system_card(inv):
    card = system_card(inv, inv.systems["SYS-003"])
    assert "**Tier:** high" in card
    assert "R-003-1" in card and "approved-with-conditions" in card
    assert "_Never reviewed._" in system_card(inv, inv.systems["SYS-002"])


def test_checklist_varies_by_tier(inv):
    high = checklist(inv.systems["SYS-003"])
    low = checklist(inv.systems["SYS-001"])
    assert "Human oversight" in high and "Human oversight" not in low
    assert "Lawful basis" in low  # SYS-001 processes personal data
    assert "Intake questions still to answer" in checklist(inv.systems["SYS-004"])


def test_summaries(inv):
    s = check(inv, AS_OF)
    md = summary_markdown(inv, s)
    assert "| high | 2 |" in md and md.index("ERROR") < md.index("WARNING")
    assert '"by_tier"' in summary_json(s)


def test_cli(capsys):
    assert main(["validate", str(EX), "--as-of", "2026-12-01"]) == 1
    assert "3 error(s)" in capsys.readouterr().out
    assert main(["tier", str(EX)]) == 0
    assert main(["card", str(EX), "SYS-003"]) == 0
    assert main(["checklist", str(EX), "SYS-005"]) == 0
    assert main(["risks", str(EX), "--system", "SYS-003"]) == 0
    assert main(["summary", str(EX), "--format", "json", "--as-of", "2026-12-01"]) == 0
    capsys.readouterr()
    assert main(["card", str(EX), "NOPE"]) == 2
    assert main(["tier", "does/not/exist"]) == 2
