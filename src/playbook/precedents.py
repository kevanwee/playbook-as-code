from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from .contract import Contract, _plain
from .locate import Clause, split_clauses
from .models import Playbook, Position


class Precedent(BaseModel):
    position_id: str
    contract: str = Field(description="file name of the signed contract")
    reading: str = Field(default="", description="the term in a few words, worded alike when alike")
    quote: str = Field(default="", description="exact words of the contract")
    silent: bool = False
    searched: str = Field(default="", description="for a silent contract, what was looked for")

    @model_validator(mode="after")
    def _evidence_or_search(self) -> Precedent:
        if self.silent and (self.quote or not self.searched.strip()):
            raise ValueError("a silent contract has no quote and says what was searched")
        if not self.silent and not (self.quote.strip() and self.reading.strip()):
            raise ValueError("an entry needs a reading and a quote, or silent and searched")
        return self


class PrecedentSet(BaseModel):
    entries: list[Precedent]

    @classmethod
    def load(cls, path: Path) -> PrecedentSet:
        return cls.model_validate_json(path.read_text(encoding="utf-8-sig"))


@dataclass
class SignedContract:
    contract: Contract
    text: str
    clauses: list[Clause]

    @classmethod
    def of(cls, contract: Contract) -> SignedContract:
        return cls(contract, _plain(contract.text), split_clauses(contract.text))

    def clause_of(self, quote: str) -> str:
        wanted = _plain(quote)
        refs = [c.ref for c in self.clauses if wanted in _plain(c.text) and c.ref != "0"]
        return ", ".join(dict.fromkeys(refs)) or "no clause number"


def precedent_problems(
    playbook: Playbook, entries: list[Precedent], signed: dict[str, SignedContract]
) -> list[str]:
    known = {p.id for p in playbook.positions}
    covered = {(e.position_id, e.contract) for e in entries}
    problems = [f"{p.id}: nothing recorded for {name}"
                for p in playbook.positions for name in signed if (p.id, name) not in covered]
    for e in entries:
        where = f"{e.position_id}, {e.contract}"
        if e.position_id not in known:
            problems.append(f"{where}: the playbook has no such position")
        elif e.contract not in signed:
            problems.append(f"{where}: that contract was not supplied")
        elif not e.silent and _plain(e.quote) not in signed[e.contract].text:
            problems.append(f"{where}: the quotation is not in the contract")
    texts: dict[str, str] = {}
    for name, item in signed.items():
        first = texts.setdefault(item.text, name)
        if first != name:
            problems.append(f"{name} has the same text as {first}: count it once")
    return problems


def _origin(position: Position, signed: dict[str, SignedContract]) -> str:
    if not position.fallback_language:
        return "None."
    wanted = _plain(position.fallback_language)
    for name, item in signed.items():
        if wanted in item.text:
            return f"Taken word for word from {name}, clause {item.clause_of(wanted)}."
    return "**New wording.** It is not in any of these contracts, so a lawyer must approve it."


def precedent_report(
    playbook: Playbook, entries: list[Precedent], signed: dict[str, SignedContract]
) -> str:
    lines = [f"# What we have agreed: {playbook.name}", "",
             f"{len(signed)} signed contracts, {len(playbook.positions)} positions. "
             "Signed contracts show what was accepted. They do not show what was refused.", ""]
    for item in signed.values():
        lines += [f"- {item.contract.name}", *[f"  - {note}" for note in item.contract.notes]]
    for p in playbook.positions:
        mine = [e for e in entries if e.position_id == p.id]
        found = [e for e in mine if not e.silent]
        counts = Counter(e.reading for e in found)
        silent = [e for e in mine if e.silent]
        lines += ["", f"## {p.topic} (`{p.id}`)", "", "| Term | Contracts |", "|---|---|",
                  *[f"| {_cell(reading)} | {n} of {len(signed)} |"
                    for reading, n in counts.most_common()]]
        if silent:
            lines.append(f"| Not addressed | {len(silent)} of {len(signed)} |")
        lines.append("")
        for e in found:
            clause = signed[e.contract].clause_of(e.quote)
            lines.append(f'- {e.contract}, clause {clause}: "{_plain(e.quote)}"')
        for e in silent:
            lines.append(f"- {e.contract}: not addressed. Searched for: {e.searched}")
        lines += ["", f"- **Ideal:** {p.ideal.strip()}",
                  f"- **Acceptable:** {p.acceptable.strip()}",
                  f"- **Walk away:** {p.walk_away.strip()}",
                  f"- **Fallback wording:** {_origin(p, signed)}"]
    return "\n".join(lines)


def _cell(text: str) -> str:
    return _plain(text).replace("|", "\\|")
