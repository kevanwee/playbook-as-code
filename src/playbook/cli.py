"""CLI: validate, schema, sample, locate, scaffold, memo, changeset."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from .changeset import AssessmentSet, changeset, memo
from .contract import evidence_problems, read_contract
from .locate import locate, split_clauses
from .models import json_schema, load_playbook
from .sample import SAMPLE_MSA
from .scaffold import scaffold


def _load(path: Path):
    try:
        return load_playbook(path)
    except ValidationError as e:
        print(f"invalid playbook {path}:\n{e}", file=sys.stderr)
        sys.exit(2)


def _emit(a, text: str) -> None:
    """Print, or save to --out where the caller can't redirect output to a file."""
    if not a.out:
        print(text)
        return
    inputs = [a.playbook, a.contract, getattr(a, "assessments", None)]
    if a.out.resolve() in [p.resolve() for p in inputs if p]:
        raise ValueError(f"--out {a.out} would overwrite an input file")
    a.out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"saved {a.out}")


def cmd_validate(a):
    for p in a.playbook:
        pb = _load(p)
        print(f"ok  {p}  ({pb.name} v{pb.version}, {len(pb.positions)} positions)")
    return 0


def cmd_schema(a):
    print(json.dumps(json_schema(), indent=2))
    return 0


def cmd_sample(a):
    print(SAMPLE_MSA, end="")
    return 0


def cmd_locate(a):
    pb = _load(a.playbook)
    clauses = split_clauses(read_contract(a.contract).text)
    for h in locate(pb, clauses):
        print(f"{h.position.id:28} clause {h.clause.ref:8} {', '.join(h.matched_terms)}")
    return 0


def cmd_scaffold(a):
    pb = _load(a.playbook)
    contract = read_contract(a.contract)
    clauses = split_clauses(contract.text)
    _emit(a, scaffold(pb, locate(pb, clauses), contract_name=contract.name,
                      identity=contract.identity()))
    return 0


def cmd_memo(a):
    pb = _load(a.playbook)
    aset = AssessmentSet.load(a.assessments)
    if not a.contract:
        unchecked = "**Evidence not checked** against the contract (no --contract)."
        _emit(a, memo(aset, pb, [unchecked, ""]))
        return 0
    contract = read_contract(a.contract)
    problems = evidence_problems(aset, contract)
    check = "Every quotation was found in this contract."
    if problems:
        check = (f"**EVIDENCE CHECK FAILED.** {len(problems)} quotation(s) are not in this "
                 "contract. Do not use this memo.")
    _emit(a, memo(aset, pb, [*contract.identity(), check, ""]))
    print("\n".join(problems), file=sys.stderr, end="\n" if problems else "")
    return 1 if problems else 0


def cmd_changeset(a):
    pb = _load(a.playbook)
    text = read_contract(a.contract).text if a.contract else None
    cs = changeset(AssessmentSet.load(a.assessments), pb, text)
    _emit(a, json.dumps(cs, indent=2))
    return 1 if cs["problems"] else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="playbook", description="Negotiation playbooks as data.")
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate")
    v.add_argument("playbook", type=Path, nargs="+")
    v.set_defaults(fn=cmd_validate)

    s = sub.add_parser("schema", help="print JSON Schema for playbook files")
    s.set_defaults(fn=cmd_schema)

    sa = sub.add_parser("sample", help="print a synthetic MSA to try the commands on")
    sa.set_defaults(fn=cmd_sample)

    lo = sub.add_parser("locate")
    lo.add_argument("playbook", type=Path)
    lo.add_argument("contract", type=Path)
    lo.set_defaults(fn=cmd_locate)

    sc = sub.add_parser("scaffold")
    sc.add_argument("playbook", type=Path)
    sc.add_argument("contract", type=Path)
    sc.set_defaults(fn=cmd_scaffold)

    me = sub.add_parser("memo")
    me.add_argument("playbook", type=Path)
    me.add_argument("assessments", type=Path)
    me.add_argument("--contract", type=Path,
                    help="show which contract this is and check every quotation is in it")
    me.set_defaults(fn=cmd_memo)

    ch = sub.add_parser("changeset")
    ch.add_argument("playbook", type=Path)
    ch.add_argument("assessments", type=Path)
    ch.add_argument("--contract", type=Path, help="verify `find` strings are verbatim")
    ch.set_defaults(fn=cmd_changeset)

    for cmd in (sc, me, ch):
        cmd.add_argument("--out", type=Path, help="save to this file instead of printing")

    a = p.parse_args(argv)
    # Windows consoles and redirected files default to a legacy code page.
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        return a.fn(a)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
