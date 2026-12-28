"""A review must be of the contract the user supplied, and must show that it is."""
import json
import zipfile
from pathlib import Path

import pytest

from playbook.cli import main
from playbook.sample import SAMPLE_MSA

ROOT = Path(__file__).resolve().parent.parent
PLAYBOOK = str(ROOT / "playbooks" / "saas-vendor.yaml")
ASSESSMENT = str(ROOT / "examples" / "sample-assessment.json")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def make_docx(path):
    """A small synthetic Word contract whose clause numbers exist only in its styles."""
    def run(text, tag="t"):
        return f"<w:r><w:{tag}>{text}</w:{tag}></w:r>"

    def para(text, level=None):
        style = f'<w:pPr><w:pStyle w:val="L{level}"/></w:pPr>' if level is not None else ""
        return f"<w:p>{style}{run(text)}</w:p>"

    def part(root, body):
        return f'<w:{root} xmlns:w="{W}">{body}</w:{root}>'

    deleted = '<w:rPr><w:del w:id="9" w:author="Beta"/></w:rPr></w:pPr>'
    struck = (para("", 1).replace("</w:pPr>", deleted).replace("<w:r><w:t></w:t></w:r>", "")
              .replace("</w:p>", f'<w:del>{run("Struck clause.", "delText")}</w:del></w:p>'))
    body = (para("SYNTHETIC SERVICES AGREEMENT") + para("between Alpha Pte. Ltd. and Beta Ltd.")
            + para("Liability", 0)
            + struck
            + para("The aggregate liability of each party shall not exceed the Fees paid.", 1)
            + f'<w:p>{run("Kept words.")}<w:del>{run("Deleted words.", "delText")}</w:del></w:p>')
    styles = "".join(
        f'<w:style w:type="paragraph" w:styleId="L{i}"><w:name w:val="L{i}"/><w:pPr><w:numPr>'
        f'<w:ilvl w:val="{i}"/><w:numId w:val="1"/></w:numPr></w:pPr></w:style>' for i in (0, 1))
    levels = "".join(
        f'<w:lvl w:ilvl="{i}"><w:start w:val="{start}"/><w:numFmt w:val="decimal"/>'
        f'<w:lvlText w:val="{text}"/></w:lvl>'
        for i, start, text in ((0, 7, "%1."), (1, 1, "%1.%2")))
    numbering = (f'<w:abstractNum w:abstractNumId="0">{levels}</w:abstractNum>'
                 '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", part("document", f"<w:body>{body}</w:body>"))
        z.writestr("word/styles.xml", part("styles", styles))
        z.writestr("word/numbering.xml", part("numbering", numbering))
        z.writestr("word/footnotes.xml",
                   part("footnotes", f"<w:footnote>{para('A side note.')}</w:footnote>"))
    return path


def test_word_contract_is_read_with_the_numbers_word_shows(tmp_path, capsys):
    contract = make_docx(tmp_path / "client.docx")
    assert main(["scaffold", PLAYBOOK, str(contract)]) == 0
    out = capsys.readouterr().out
    assert out.count("**Clause 7.1**") == 1 and "**Clause 7.2**" not in out
    assert "Deleted words" not in out


def test_scaffold_opens_with_the_identity_of_the_contract(tmp_path, capsys):
    contract = make_docx(tmp_path / "client.docx")
    main(["scaffold", PLAYBOOK, str(contract)])
    top = capsys.readouterr().out[:900]
    assert "client.docx" in top
    assert "SYNTHETIC SERVICES AGREEMENT" in top and "Alpha Pte. Ltd." in top


def test_parts_that_were_not_read_are_reported(tmp_path, capsys):
    main(["scaffold", PLAYBOOK, str(make_docx(tmp_path / "client.docx"))])
    out = capsys.readouterr().out
    assert "Not read: footnotes" in out and "tracked changes" in out


def test_text_a_reader_cannot_see_is_reported_in_the_scaffold_and_the_memo(tmp_path, capsys):
    hidden = tmp_path / "hidden.docx"
    with (zipfile.ZipFile(make_docx(tmp_path / "client.docx")) as source,
          zipfile.ZipFile(hidden, "w") as z):
        for name in source.namelist():
            z.writestr(name, source.read(name).decode().replace(
                "<w:r><w:t>Kept words.", "<w:r><w:rPr><w:vanish/></w:rPr><w:t>Kept words."))
    for command in (["scaffold", PLAYBOOK], ["memo", PLAYBOOK, ASSESSMENT, "--contract"]):
        main([*command, str(hidden)])
        out = capsys.readouterr().out
        assert 'WARNING' in out and '(formatted as hidden): "Kept words."' in out


def test_memo_fails_when_the_evidence_is_from_another_contract(tmp_path, capsys):
    contract = make_docx(tmp_path / "client.docx")
    assert main(["memo", PLAYBOOK, ASSESSMENT, "--contract", str(contract)]) == 1
    out = capsys.readouterr()
    assert "SYNTHETIC SERVICES AGREEMENT" in out.out
    assert "liability-cap" in out.err and "not in the contract" in out.err
    assert "EVIDENCE CHECK FAILED" in out.out


@pytest.fixture
def sample(tmp_path):
    path = tmp_path / "sample.md"
    path.write_text(SAMPLE_MSA, encoding="utf-8")
    return str(path)


def test_memo_passes_when_every_quotation_is_in_the_contract(sample, capsys):
    assert main(["memo", PLAYBOOK, ASSESSMENT, "--contract", sample]) == 0
    assert "Every quotation was found" in capsys.readouterr().out


def test_memo_without_a_contract_says_the_evidence_is_unchecked(capsys):
    assert main(["memo", PLAYBOOK, ASSESSMENT]) == 0
    assert "Evidence not checked" in capsys.readouterr().out


def test_missing_verdict_needs_no_quotation_but_others_do(tmp_path, sample, capsys):
    raw = json.loads(Path(ASSESSMENT).read_text("utf-8"))
    raw["assessments"] = [{**raw["assessments"][0], "evidence": "silent"}]
    path = tmp_path / "a.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    assert main(["memo", PLAYBOOK, str(path), "--contract", sample]) == 1
    capsys.readouterr()


@pytest.mark.parametrize("home", [".claude", ".agents", ".codex"])
def test_a_file_inside_an_installed_skill_is_refused_as_the_contract(tmp_path, capsys, home):
    folder = tmp_path / home / "skills" / "playbook-review" / "examples"
    folder.mkdir(parents=True)
    contract = folder / "sample-msa.md"
    contract.write_text(SAMPLE_MSA, encoding="utf-8")
    assert main(["scaffold", PLAYBOOK, str(contract)]) == 2
    out = capsys.readouterr()
    assert "installed skill" in out.err and not out.out


@pytest.mark.parametrize("name, data", [("scan.pdf", b"%PDF-1.7\xff\xfe"), ("broken.docx", b"nope"),
                                        ("empty.txt", b"  \n")])
def test_an_unreadable_contract_stops_the_review(tmp_path, capsys, name, data):
    (tmp_path / name).write_bytes(data)
    assert main(["scaffold", PLAYBOOK, str(tmp_path / name)]) == 2
    out = capsys.readouterr()
    assert name in out.err and not out.out


def test_no_contract_file_ships_for_an_assistant_to_mistake_for_the_users():
    assert SAMPLE_MSA.startswith("SYNTHETIC SAMPLE")
    parties = "This Master Subscription Agreement is made between"
    files = [p for p in ROOT.rglob("*") if p.suffix in (".md", ".txt", ".json", ".yaml", ".docx")]
    assert not [p for p in files if parties in p.read_text("utf-8", errors="ignore")]
    assert "examples/" not in (ROOT / "SKILL.md").read_text("utf-8")


def test_out_saves_exactly_what_would_have_been_printed(sample, tmp_path, capsys):
    for args in (["scaffold", PLAYBOOK, sample],
                 ["memo", PLAYBOOK, ASSESSMENT, "--contract", sample],
                 ["changeset", PLAYBOOK, ASSESSMENT, "--contract", sample]):
        assert main(args) == 0
        printed = capsys.readouterr().out
        out = tmp_path / args[0]
        assert main([*args, "--out", str(out)]) == 0
        assert out.read_text("utf-8") == printed
        assert str(out) in capsys.readouterr().out


def test_a_memo_that_fails_the_evidence_check_says_so_in_the_saved_file(tmp_path, capsys):
    contract, out = make_docx(tmp_path / "client.docx"), tmp_path / "memo.md"
    assert main(["memo", PLAYBOOK, ASSESSMENT, "--contract", str(contract), "--out", str(out)]) == 1
    assert "EVIDENCE CHECK FAILED" in out.read_text("utf-8")
    capsys.readouterr()


@pytest.mark.parametrize("name", ["client.docx", "sample.md"])
def test_out_never_overwrites_an_input(sample, tmp_path, capsys, name):
    make_docx(tmp_path / "client.docx")
    path = tmp_path / name
    before = path.read_bytes()
    assert main(["scaffold", PLAYBOOK, str(path), "--out", str(path)]) == 2
    assert path.read_bytes() == before
    capsys.readouterr()
