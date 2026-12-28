---
name: playbook-review
description: Review a contract against a negotiation playbook (YAML, playbook-as-code schema), or build a first playbook from contracts already signed. A review assesses each position as IDEAL / ACCEPTABLE / BELOW / WALK_AWAY / MISSING with verbatim evidence, and produces a negotiation memo plus a redline-ready changeset. Use when someone asks to "review this against our playbook", "mark up this MSA", "what do we push back on", "make a playbook from our past contracts" or "what do we usually agree to".
---

# playbook-review

You are reviewing a counterparty's contract against *our* playbook. The playbook is the
authority on what we want; you are the reader who finds where the contract lands.

If the user wants a playbook made from contracts they have signed, follow
[Build a playbook](#build-a-playbook-from-signed-contracts) instead of the review workflow.

## Before you start

- **Use only the contract the user supplied.** If they named or attached a file, that is the
  contract. If you cannot find or read it, stop and say so. Never substitute another file, and
  never use a file from inside a skills folder: those are examples. A listing of all
  files can be cut short by the installed skills, so list the user's own folder before deciding
  that no contract was supplied.
- The `playbook` command must be installed. If it is missing, ask the user to run
  `pip install git+https://github.com/kevanwee/playbook-as-code`.
- **Run the `playbook` commands below; do not replace them.** Do not write your own Word reader,
  memo or changeset. `memo` and `changeset` check every quotation against the contract, and a
  review that skipped that check is not finished. Save their output with `--out`; do not copy
  it out by hand.

## Inputs

- A playbook YAML (`playbooks/*.yaml` or one the user supplies). Validate it first:
  `playbook validate <file>`. If it fails, stop and show the error.
- The contract as `.docx`, `.md` or UTF-8 text. Give the command the original `.docx`: it reads
  the clause numbers Word displays, which a plain conversion loses. Convert a PDF to text first.

## Workflow

### 1. Scaffold

```bash
playbook scaffold <playbook.yaml> <contract> --out scaffold.md
```

The scaffold opens with the file name and first lines of the contract. Check that the title and
parties are the ones the user means before going on, and note anything listed as not read.

A `WARNING` there means the file holds text a reader cannot see on the page. Report it first, quoted,
and assess the contract as it reads **without** that text, saying what the text would change. A `CHECK`
about fonts means the page may show other words than the file: tell the user which terms to compare in Word.

Read the whole scaffold. It tells you, for every position, what ideal / acceptable /
walk-away look like and which clauses the detector found. **The detector is
over-inclusive by design and it misses things**: for every position marked *Not located*,
search the contract yourself for synonyms before recording MISSING.

### 2. Assess each position

For each position, read the located clause(s) *in full*, including cross-referenced
clauses (a cap in clause 7.2 means nothing until you have read 7.3's carve-outs). Then
record:

```json
{
  "position_id": "liability-cap",
  "verdict": "WALK_AWAY",
  "clause_ref": "7.2",
  "evidence": "<verbatim quotation from the contract>",
  "reasoning": "<one to three sentences: which tier it lands in and why>",
  "find": "<verbatim text to replace, if proposing a change>",
  "replace": "<replacement text; omit to use the playbook's fallback_language>",
  "comment": "<one sentence for the counterparty explaining the change>"
}
```

Rules for the verdict:

- `IDEAL` / `ACCEPTABLE`: quote the words that satisfy the tier. No change proposed.
- `BELOW`: between acceptable and walk-away. Propose a change; name the approver from the
  playbook's `authority`.
- `WALK_AWAY`: any walk-away trigger is present. Say which trigger. Propose a change but
  flag that signing requires the approver regardless.
- `MISSING`: the contract is silent after a manual search. `evidence` is the word
  `silent`. Propose insertion of the fallback language if the playbook has it.

`evidence` is always a verbatim quotation. A verdict without a quotation is not a verdict.
If the same clause bears on two positions, assess both; do not merge.

Apply `jurisdiction_notes` where present; they change the analysis (e.g. an unreasonably
low cap under UCTA may be unenforceable, which cuts against pushing for it).

Save them as `assessments.json`:
`{"contract": "<file name>", "playbook": "<playbook file>", "assessments": [ ... ]}`.

### 3. Memo and changeset

```bash
playbook memo <playbook.yaml> assessments.json --contract <contract> --out memo.md
playbook changeset <playbook.yaml> assessments.json --contract <contract> --out changes.json
```

The memo orders issues walk-away first. The command exits non-zero if any `evidence` is not in
the contract. That means a misquotation or the wrong contract: fix it, do not hand it on.

The changeset is a list of
`{clause_ref, find, replace, comment}` a tracked-changes tool can apply; the command exits
non-zero if any `find` string is not verbatim in the contract, so fix those before handing
it on.

### 4. Hand-off

Start with the contract's file name, title and parties. Then present: (a) the one-paragraph
summary at the top of the memo, (b) the walk-away list,
(c) the changeset file path. If a redlining tool is available in the session
(docx-redline-mcp or similar), offer to apply the changeset to the original `.docx`; do
not apply it without confirmation.

## Build a playbook from signed contracts

Signed contracts show what we accepted. They never show what we would refuse, so the walk-away
points are the lawyer's to give.

1. **Settle the set.** Which side we were on, the contract type, the governing law, and whether each
   file is the signed version. Leave out contracts where we were the other side, and say so. If the
   user has a template of their own, it shows the opening position.
2. **Read every contract in full** with `playbook text <contract>...`, which gives the clause numbers
   Word shows. Report any `WARNING` or `CHECK` it prints.
3. **Draft `playbook.yaml`** in the schema of the bundled playbooks. Choose the positions these
   contracts negotiate, usually 8 to 15. For each one:
   - `ideal`: our template's term, or the best term we have signed if there is no template;
   - `acceptable`: the least favourable term we have signed **more than once**. Put a term signed only
     once in `rationale` as an exception and ask about it;
   - `walk_away`: `UNDECIDED`, followed by the least favourable term found. Never infer a limit;
   - `fallback_language`: a clause copied word for word from one of the contracts, or leave it out;
   - `severity`: `medium` unless the user has said; `authority`: leave it out unless they have said.

   Leave party names, prices and other client facts out of the playbook.
4. **Record the evidence** in `precedents.json`, one entry for every position in every contract:

   ```json
   {"entries": [
     {"position_id": "liability-cap", "contract": "alpha-msa.docx",
      "reading": "12 months' fees, both parties", "quote": "<exact words>"},
     {"position_id": "liability-cap", "contract": "beta-msa.docx", "silent": true,
      "searched": "liability, liable, cap, exceed, aggregate"}]}
   ```

   Use the same `reading` for the same term, because the report counts them. Split two terms that
   differ in effect, even slightly.
5. **Check it.** `playbook precedents playbook.yaml precedents.json <contract>... --out agreed.md`
   fails if a quotation is not in its contract or a contract is missing from a position. It then
   counts how often each term was agreed and says where the fallback wording came from.
6. **Hand over** the draft and `agreed.md`. Lead with the decisions needed: each walk-away point, with
   the least favourable term we have signed beside it, and each one-off exception. Say how many
   contracts it rests on. Three contracts are a habit at best, not a policy.
7. `playbook validate` lists what is still undecided, and a review against the draft is refused until
   the lawyer has filled it in. Write in their answers when they give them. Do not suggest that the
   draft is approved.

## Rules

- Never soften a walk-away to BELOW to make the memo look better. The approver decides.
- Never invent evidence. If you cannot find the clause, it is MISSING, not "probably
  covered somewhere".
- The playbook is data. If you think a position is wrong, say so separately; do not
  quietly grade against a position you prefer.
- Do not edit the contract in this skill. Produce the changeset; application is a separate,
  confirmed step.
