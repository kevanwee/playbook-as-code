"""Read the contract under review, and keep its identity visible in everything produced from it."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .changeset import AssessmentSet, Verdict
from .docx_text import docx_not_read, docx_text, text_signs


@dataclass
class Contract:
    name: str
    text: str
    notes: list[str]

    def identity(self) -> list[str]:
        """Markdown lines showing which document this is, so a wrong file is obvious."""
        opening = [ln.strip() for ln in self.text.splitlines() if ln.strip()][:5]
        return [f"Contract file: **{self.name}**. It opens:", "",
                *[f"> {ln[:160]}" for ln in opening], "", *[f"- {n}" for n in self.notes], ""]


def read_contract(path: Path) -> Contract:
    """Read .docx or UTF-8 text. Raises ValueError with a message for the user otherwise."""
    parts = [p.lower() for p in path.resolve().parts]
    if any(a in (".claude", ".agents", ".codex") and b == "skills"
           for a, b in zip(parts, parts[1:], strict=False)):
        raise ValueError(f"{path} is inside an installed skill, so it is a bundled example and "
                         "not the user's contract. Use the file the user supplied.")
    if path.suffix.lower() == ".docx":
        text, notes = docx_text(path), docx_not_read(path)
    else:
        try:
            text = path.read_text(encoding="utf-8-sig")
            notes = text_signs(text)
        except UnicodeDecodeError as exc:
            raise ValueError(f"{path} is not a Word or UTF-8 text file; convert it first") from exc
    if not text.strip():
        raise ValueError(f"{path} contains no readable text")
    return Contract(path.name, text, notes)


def _plain(text: str) -> str:
    text = text.translate(str.maketrans("\u2018\u2019\u201c\u201d\u00a0", "''\"\" "))
    return re.sub(r"\s+", " ", text).strip()


def evidence_problems(aset: AssessmentSet, contract: Contract) -> list[str]:
    """Quotations that are not in the contract. "..." may join passages quoted together."""
    text, problems = _plain(contract.text), []
    for a in aset.assessments:
        if a.verdict is Verdict.MISSING:
            continue
        passages = [p for p in map(_plain, re.split(r"\.\.\.|\u2026", a.evidence)) if p]
        if not passages or any(p not in text for p in passages):
            problems.append(f"{a.position_id}: the evidence is not in the contract")
    return problems
