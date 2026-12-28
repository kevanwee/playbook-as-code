import json
from pathlib import Path

import pytest
import yaml

from playbook.cli import main

ROOT = Path(__file__).resolve().parent.parent
CAP = "Neither party's liability shall exceed the Fees paid in the preceding twelve months."
ALPHA = f"SYNTHETIC AGREEMENT\nAlpha and Orchard\n7. Liability\n7.1 {CAP}\n8. Notices\n8.1 Email.\n"
BETA = "SYNTHETIC AGREEMENT\nBeta and Orchard\n1. Services\n1.1 Beta provides the Services.\n"
POSITION = {"id": "liability-cap", "topic": "Liability cap", "ideal": "12 months' fees.",
            "acceptable": "12 months' fees.", "walk_away": "UNDECIDED. Lowest signed: 12 months.",
            "detect": {"any_of": ["liability"]}, "fallback_language": CAP}
FOUND = {"position_id": "liability-cap", "contract": "alpha.md",
         "reading": "12 months' fees", "quote": CAP}
SILENT = {"position_id": "liability-cap", "contract": "beta.md", "silent": True,
          "searched": "liability, liable, cap"}


@pytest.fixture
def run(tmp_path, capsys):
    (tmp_path / "alpha.md").write_text(ALPHA, encoding="utf-8")
    (tmp_path / "beta.md").write_text(BETA, encoding="utf-8")

    def go(entries, contracts=("alpha.md", "beta.md"), **position):
        playbook, evidence = tmp_path / "playbook.yaml", tmp_path / "precedents.json"
        playbook.write_text(yaml.safe_dump({
            "name": "Draft", "side": "customer", "contract_type": "services",
            "positions": [{**POSITION, **position}]}), encoding="utf-8")
        evidence.write_text(json.dumps({"entries": entries}), encoding="utf-8")
        code = main(["precedents", str(playbook), str(evidence),
                     *(str(tmp_path / c) for c in contracts)])
        got = capsys.readouterr()
        return code, got.out + got.err

    return go


def test_the_report_counts_terms_and_gives_the_clause(run):
    code, text = run([FOUND, SILENT])
    assert code == 0
    assert "| 12 months' fees | 1 of 2 |" in text and "| Not addressed | 1 of 2 |" in text
    assert "alpha.md, clause 7.1" in text and "Searched for: liability, liable, cap" in text
    assert "Taken word for word from alpha.md, clause 7.1" in text


@pytest.mark.parametrize("entries, message", [
    ([FOUND], "nothing recorded for beta.md"),
    ([{**FOUND, "quote": "Liability is unlimited."}, SILENT], "quotation is not in the contract"),
    ([{**FOUND, "position_id": "term"}, FOUND, SILENT], "no such position"),
    ([{**FOUND, "contract": "gamma.md"}, FOUND, SILENT], "not supplied"),
    ([FOUND, {**SILENT, "searched": ""}], "says what was searched"),
    ([{**FOUND, "reading": ""}, SILENT], "needs a reading and a quote"),
], ids=["gap", "misquotation", "position", "contract", "search", "reading"])
def test_evidence_that_does_not_hold_up_is_refused(run, entries, message):
    code, text = run(entries)
    assert code != 0 and message in text and "What we have agreed" not in text


def test_the_same_contract_twice_is_not_counted_twice(run, tmp_path):
    (tmp_path / "copy.md").write_text(ALPHA, encoding="utf-8")
    code, text = run([FOUND, SILENT, {**FOUND, "contract": "copy.md"}],
                     contracts=("alpha.md", "beta.md", "copy.md"))
    assert code == 1 and "copy.md has the same text as alpha.md" in text


def test_wording_from_none_of_the_contracts_is_marked_as_new(run):
    assert "**New wording.**" in run([FOUND, SILENT], fallback_language="Liability is nil.")[1]


def test_a_review_waits_until_the_walk_away_points_are_decided(run, tmp_path, capsys):
    run([FOUND, SILENT])
    playbook, contract = str(tmp_path / "playbook.yaml"), str(tmp_path / "alpha.md")
    assert main(["validate", playbook]) == 1
    assert "undecided: liability-cap: walk_away" in capsys.readouterr().out
    assert main(["scaffold", playbook, contract]) == 2
    assert "A lawyer has not decided: liability-cap: walk_away" in capsys.readouterr().err
    assert main(["locate", playbook, contract]) == 0
    capsys.readouterr()
    run([FOUND, SILENT], walk_away="Uncapped.")
    assert main(["validate", playbook]) == 0
    assert main(["scaffold", playbook, contract]) == 0


def test_text_shows_the_words_of_every_contract(tmp_path, run, capsys):
    assert main(["text", str(tmp_path / "alpha.md"), str(tmp_path / "beta.md")]) == 0
    out = capsys.readouterr().out
    assert "=== alpha.md" in out and "=== beta.md" in out and CAP in out
