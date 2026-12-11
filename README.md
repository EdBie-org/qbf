# QBF: Question Bank Format

QBF is an open, versioned file format for question banks: questions with
their answer keys, marking rubrics, worked solutions, syllabus topics and
figures, in one `.qbf` file. A `.qbf` file is a ZIP archive with a fixed
layout, the way `.docx` and `.epub` are.

This repository holds:

- **The specification**: [`spec/QBF-1.0.md`](spec/QBF-1.0.md), with JSON
  Schemas in [`schema/`](schema/).
- **The `qbf` command** (Python 3.10+, no dependencies) to validate,
  inspect, pack, unpack and convert banks.
- **Tools for building banks from exam papers** in [`tools/`](tools/):
  rendering PDF pages for transcription, checking a transcript against the
  PDF's text layer, cropping figures, matching repeated questions across
  sets, reading answer keys. The method is described in
  [`docs/METHOD.md`](docs/METHOD.md).

Question banks themselves are not part of this repository. Exam papers
belong to the bodies that set them; check a paper's terms before you
publish a bank built from it.

## What is in a `.qbf` file

```
physics.qbf
├── mimetype          "application/vnd.qbf+zip", stored first, uncompressed
├── manifest.json     { "format": "qbf", "version": "1.0", "title": "…", … }
├── questions.json    { "questions": [ … ] }
└── images/…          figures the questions name
```

A question looks like this:

```json
{
  "type": "short_answer",
  "stem": "State Ohm's law.",
  "marks": 2,
  "word_limit": 40,
  "topics": ["Science > Physics > Electricity"],
  "rubric": {
    "criteria": [
      { "key": "law", "label": "States the law", "marks": 1,
        "config": { "kind": "noul", "statement": "The answer states that current is proportional to potential difference." } },
      { "key": "condition", "label": "Names the condition", "marks": 1,
        "config": { "kind": "noul", "statement": "The answer says the temperature stays the same." } }
    ],
    "rules": [{ "rule": "sum", "of": ["law", "condition"] }]
  },
  "editorial": "At constant temperature, $V \\propto I$, so $V = IR$."
}
```

Six question types: `mcq`, `msq`, `true_false`, `numeric`, `short_answer`
and `long_answer`. Text is Markdown with TeX maths in `$…$`.

## The `qbf` command

```sh
pip install qbf            # or, from a checkout: pip install .

qbf validate physics.qbf
qbf info physics.qbf
qbf unpack physics.qbf -d physics/
qbf pack physics/ -o physics.qbf
qbf convert chapter.zip -o physics.qbf --title "Class X Physics" --licence CC-BY-4.0
```

`convert` takes a folder or zip holding `questions.json` (the
`edbie.questions/v1` format) and its `images/`, adds the manifest, and
checks the result. Nothing is written if the bank has problems, unless you
pass `--force`.

From Python:

```python
import qbf

bank = qbf.read("physics.qbf")
for where, problem in qbf.check(bank):
    print(where, problem)
```

## Versions

`manifest.json` says which version of the specification a file follows,
as `MAJOR.MINOR`. Minor versions only add optional fields, so a reader of
1.0 can read a 1.3 file, ignoring what it does not know; a new major
version may change anything, and readers refuse majors they do not know.
See section 5 of the specification.

## Who reads QBF

[EdBie](https://edbie.neocrates.org), an assessment platform, imports and
exports `.qbf` banks. QBF began as EdBie's bank export format
(`edbie.questions/v1`), which is why `questions.json` may carry that name.

## Licence

Apache License 2.0. See [`LICENSE`](LICENSE).
