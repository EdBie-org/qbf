import io
import json
import zipfile
from pathlib import Path

import jsonschema
import pytest

import qbf
from qbf.cli import main

ROOT = Path(__file__).resolve().parent.parent
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 16


def questions(*items):
    return {"format": "edbie.questions/v1", "questions": list(items)}


MCQ = {
    "type": "mcq", "stem": "Which gas do plants take in?", "marks": 1,
    "options": [{"body": "Oxygen"}, {"body": "Carbon dioxide", "correct": True}],
}
WRITTEN = {
    "type": "short_answer", "stem": "State Ohm's law.", "marks": 2, "word_limit": 40,
    "images": ["images/circuit.png"], "topics": ["Science > Physics > Electricity"],
    "rubric": {
        "criteria": [
            {"key": "law", "label": "States the law", "marks": 1,
             "config": {"kind": "noul", "statement": "The answer states V is proportional to I."}},
            {"key": "temp", "label": "Names the condition", "marks": 1,
             "config": {"kind": "noul", "statement": "The answer says temperature stays the same."}},
        ],
        "rules": [{"rule": "sum", "of": ["law", "temp"]},
                  {"rule": "word_limit", "every": 10, "deduct": 1, "max": 1}],
    },
}


def bank_bytes(qs=None, manifest=None, files=None):
    buffer = io.BytesIO()
    qbf.write(buffer, {"title": "Physics", **(manifest or {})}, qs or questions(MCQ, WRITTEN),
              {"images/circuit.png": PNG} if files is None else files)
    return buffer.getvalue()


def test_a_written_file_identifies_itself_and_reads_back():
    data = bank_bytes()
    # Spec 1.1: the media type sits at byte 38, readable without unzipping.
    assert data[30:38] == b"mimetype"
    assert data[38:61] == b"application/vnd.qbf+zip"
    bank = qbf.read(data)
    assert bank.manifest["format"] == "qbf" and bank.manifest["version"] == "1.0"
    assert bank.questions["questions"][1]["word_limit"] == 40
    assert bank.files == {"images/circuit.png": PNG}
    assert qbf.check(bank) == []


def rewrite(data, change):
    """Copy an archive's entries through `change(name, bytes) -> (name, bytes) | None`."""
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as dst:
        for entry in src.infolist():
            kept = change(entry.filename, src.read(entry))
            if kept:
                info = zipfile.ZipInfo(kept[0])
                info.compress_type = entry.compress_type
                dst.writestr(info, kept[1])
    return out.getvalue()


def test_unsafe_or_foreign_archives_are_refused():
    with pytest.raises(qbf.QbfError, match="not a ZIP"):
        qbf.read(b"hello")
    plain = io.BytesIO()
    with zipfile.ZipFile(plain, "w") as archive:
        archive.writestr("questions.json", "{}")
    with pytest.raises(qbf.QbfError, match="first entry"):
        qbf.read(plain.getvalue())
    escaping = rewrite(bank_bytes(), lambda n, b: ("../evil.png", b) if n == "images/circuit.png" else (n, b))
    with pytest.raises(qbf.QbfError, match="unsafe entry"):
        qbf.read(escaping)
    wrong_type = rewrite(bank_bytes(), lambda n, b: (n, b"application/zip") if n == "mimetype" else (n, b))
    with pytest.raises(qbf.QbfError, match="mimetype"):
        qbf.read(wrong_type)


def with_manifest(data, **fields):
    def change(name, content):
        if name == "manifest.json":
            manifest = json.loads(content)
            manifest.update(fields)
            return name, json.dumps(manifest).encode()
        return name, content
    return rewrite(data, change)


def test_versions_follow_the_major_minor_rules():
    with pytest.raises(qbf.QbfError, match="QBF 2.x is not supported"):
        qbf.read(with_manifest(bank_bytes(), version="2.0"))
    # A later minor reads, says so, and ignores fields it does not know.
    later = qbf.read(with_manifest(bank_bytes(qs=questions(dict(MCQ, hint="Think leaves"))), version="1.3"))
    assert "fields added since are ignored" in later.notes[0]
    assert qbf.check(later) == []
    # The same unknown field in a 1.0 file is a typing mistake.
    same = qbf.read(bank_bytes(qs=questions(dict(MCQ, hint="Think leaves"))))
    assert ("question 1", "unknown field 'hint'") in qbf.check(same)
    # Private extensions are always ignored.
    private = qbf.read(bank_bytes(qs=questions(dict(MCQ, **{"x-origin": "2024 Q3"}))))
    assert qbf.check(private) == []


@pytest.mark.parametrize(
    "question, problem",
    [
        (dict(MCQ, options=[{"body": "a", "correct": True}, {"body": "b", "correct": True}]),
         "an mcq marks exactly one option correct"),
        (dict(MCQ, word_limit=40), "word_limit is for short_answer and long_answer only"),
        (dict(WRITTEN, word_limit=0), "word_limit must be a whole number from 1 to 2000"),
        (dict(WRITTEN, images=["images/missing.png"]), "names a figure that is not in the file: 'images/missing.png'"),
        ({"type": "numeric", "stem": "g?", "marks": 1}, "a numeric question needs a number as answer"),
        ({"type": "long_answer", "stem": "Explain.", "marks": 3,
          "marking_scheme": [{"marks": 1, "text": "a"}, {"marks": 1, "text": "b"}]},
         "marking_scheme points must add up to the question's marks"),
        (dict(WRITTEN, rubric=dict(WRITTEN["rubric"], rules=[{"rule": "sum", "of": ["nope"]}])),
         "a sum rule lists known criteria, each once"),
        (dict(WRITTEN, rubric=dict(WRITTEN["rubric"], rules=[{"rule": "word_limit", "every": 10, "deduct": 2, "max": 1}])),
         "a word_limit rule needs every 1-2000, deduct and max whole, max >= deduct"),
        (dict(MCQ, topics=["A > B > C > D > E"]), "topic 'A > B > C > D > E' must be 1-4 names joined by '>'"),
    ],
)
def test_the_rules_of_section_3_and_4_are_checked(question, problem):
    bank = qbf.read(bank_bytes(qs=questions(question)))
    assert problem in [message for _, message in qbf.check(bank)]


def test_question_count_must_match_when_given():
    bank = qbf.read(bank_bytes(manifest={"question_count": 5}))
    assert ("manifest", "question_count is 5 but there are 2 questions") in qbf.check(bank)


def test_words_are_counted_as_the_spec_says():
    assert qbf.count_words("- first point\n* second $ x^2 $") == 4
    assert qbf.count_words("don't stop at 3.5 m/s") == 5


def test_the_published_schemas_accept_what_the_checker_accepts():
    bank = qbf.read(bank_bytes())
    manifest_schema = json.loads((ROOT / "schema/qbf-manifest-1.0.schema.json").read_text())
    questions_schema = json.loads((ROOT / "schema/qbf-questions-1.0.schema.json").read_text())
    jsonschema.validate(bank.manifest, manifest_schema)
    jsonschema.validate(bank.questions, questions_schema)
    bad = questions(dict(MCQ, word_limit=40))
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, questions_schema)


def test_convert_turns_a_questions_zip_into_a_valid_qbf(tmp_path):
    source = tmp_path / "chapter.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("questions.json", json.dumps(questions(MCQ, WRITTEN)))
        archive.writestr("images/circuit.png", PNG)
    out = tmp_path / "physics.qbf"
    assert main(["convert", str(source), "-o", str(out), "--title", "Physics", "--licence", "CC-BY-4.0"]) == 0
    bank = qbf.read(out)
    assert bank.manifest["title"] == "Physics" and bank.manifest["question_count"] == 2
    assert bank.manifest["licence"] == "CC-BY-4.0"
    assert main(["validate", str(out)]) == 0
    # A bank with problems is not written unless forced.
    broken = tmp_path / "broken.zip"
    with zipfile.ZipFile(broken, "w") as archive:
        archive.writestr("questions.json", json.dumps(questions(dict(WRITTEN, images=["images/gone.png"]))))
    assert main(["convert", str(broken), "-o", str(tmp_path / "b.qbf"), "--title", "B"]) == 1
    assert not (tmp_path / "b.qbf").exists()


def test_pack_and_unpack_round_trip(tmp_path):
    original = tmp_path / "bank.qbf"
    original.write_bytes(bank_bytes())
    assert main(["unpack", str(original), "-d", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out/images/circuit.png").read_bytes() == PNG
    repacked = tmp_path / "again.qbf"
    assert main(["pack", str(tmp_path / "out"), "-o", str(repacked)]) == 0
    assert qbf.read(repacked).questions == qbf.read(original).questions
