# QBF: Question Bank Format, version 1.0

Status: Draft for 1.0. Date: 2026-12-11.

A `.qbf` file holds one question bank: questions with their answer keys,
marking rubrics, worked solutions, syllabus topics and figures. It is a
ZIP archive with a fixed layout, in the way `.docx`, `.odt` and `.epub`
are ZIP archives.

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be read as
described in RFC 2119.

## 1. Container

A QBF file is a ZIP archive (APPNOTE 6.3) whose entries use the STORED or
DEFLATE methods only. It MUST NOT be encrypted or split across volumes.
The file extension is `.qbf`.

### 1.1 `mimetype`

The first entry MUST be named `mimetype`, be STORED (not compressed),
carry no extra field, and contain exactly these ASCII bytes, with no line
break:

    application/vnd.qbf+zip

A program can then identify a QBF file from its first 61 bytes without
unzipping it: the entry name `mimetype` starts at byte 30 and the media
type at byte 38. (`application/vnd.qbf+zip` is not yet registered with
IANA.)

### 1.2 Entries

| Entry | Required | Holds |
|---|---|---|
| `mimetype` | yes | the media type (1.1) |
| `manifest.json` | yes | the bank's metadata and the format version (section 2) |
| `questions.json` | yes | the questions (section 3) |
| `images/…` | when referenced | figures named by questions |

Other entries MAY be present; readers ignore entries they do not know.

### 1.3 Paths

Entry names are UTF-8, use `/` as the separator, and are case-sensitive.
They MUST NOT be absolute, MUST NOT contain `..` segments, backslashes or
NUL, and MUST be unique. A question names a figure by its entry name, for
example `images/q12.png`. Readers SHOULD also resolve a bare file name
(`q12.png`) under `images/`.

### 1.4 Text encoding

`manifest.json` and `questions.json` are UTF-8 JSON (RFC 8259) without a
byte order mark.

## 2. Manifest

```json
{
  "format": "qbf",
  "version": "1.0",
  "title": "Class X Science: Electricity",
  "description": "Board-paper questions, 2020-2025.",
  "language": "en",
  "exam": "CBSE Class X",
  "licence": "CC-BY-4.0",
  "source": { "name": "Central Board of Secondary Education", "url": "https://www.cbse.gov.in/" },
  "generator": { "name": "qbf", "version": "0.1.0" },
  "created": "2026-12-11T09:30:00Z",
  "question_count": 160
}
```

| Field | Required | Meaning |
|---|---|---|
| `format` | yes | always `"qbf"` |
| `version` | yes | `"MAJOR.MINOR"` of this specification the file follows (section 5) |
| `title` | yes | the bank's name, 1–200 characters |
| `description` | no | free text |
| `language` | no | BCP 47 tag of the questions' main language (`en`, `hi`) |
| `exam` | no | the examination or course the bank serves |
| `licence` | no | an SPDX licence identifier, or free text |
| `source` | no | where the questions come from: `name`, `url` |
| `generator` | no | the program that wrote the file: `name`, `version` |
| `created` | no | RFC 3339 time the file was written |
| `question_count` | no | the number of questions; when present it MUST match |

## 3. Questions

`questions.json` is an object with a `questions` array of one or more
question objects:

```json
{
  "format": "edbie.questions/v1",
  "questions": [
    { "type": "mcq", "stem": "Which gas do plants take in for photosynthesis?", "marks": 1,
      "options": [{ "body": "Oxygen" }, { "body": "Carbon dioxide", "correct": true }] },
    { "type": "short_answer", "stem": "State Ohm's law.", "marks": 2, "word_limit": 40,
      "rubric": { "criteria": [], "rules": [] },
      "editorial": "The current through a conductor is proportional to the potential difference across it.",
      "topics": ["Science > Physics > Electricity"] }
  ]
}
```

`format` MAY be present for programs that read `questions.json` on its
own; when present it MUST be `"edbie.questions/v1"`, the name this
question format had before QBF.

### 3.1 Text

`stem`, option `body`, `editorial` and `model_answer` are Markdown
(CommonMark, with GitHub tables) with TeX mathematics between `$…$`
(inline) and `$$…$$` (display). `\ce{…}` (mhchem) is allowed for
chemistry. A literal dollar sign is written `\$`.

### 3.2 Fields

| Field | Types | Meaning |
|---|---|---|
| `type` | all | `mcq`, `msq`, `true_false`, `numeric`, `short_answer`, `long_answer` |
| `stem` | all | the question, non-empty |
| `marks` | all | whole number, at least 1 |
| `difficulty` | all | `easy`, `medium` (default) or `hard`: the author's label |
| `options` | `mcq`, `msq` | at least two; `{ body, correct?, image? \| images? }` |
| `answer` | `true_false`, `numeric` | `true`/`false`, or the expected number |
| `tolerance_percent` | `numeric` | accepted relative error, 0–100; absent means exact |
| `images` | all | stem figures, in order, at most four |
| `tags` | all | free labels, such as the paper a question came from |
| `topics` | all | syllabus paths, `"Subject > Topic > Subtopic > Skill"` (1–4 names), at most eight |
| `editorial` | all | the worked solution learners see after marking |
| `word_limit` | `short_answer`, `long_answer` | soft length in words, 1–2000 (section 3.5) |
| `model_answer` | `short_answer`, `long_answer` | a reference answer |
| `marking_scheme` | `short_answer`, `long_answer` | value points `[{ marks, text }]` adding up to `marks` |
| `rubric` | `short_answer`, `long_answer` | a full marking rubric (section 4); not together with `marking_scheme` |
| `variables`, `constraints`, `answer_formula`, `answer_places` | all | parameterised questions (section 3.4) |

Choice keys: an `mcq` has exactly one option with `"correct": true`, an
`msq` at least one. An option has text, figures, or both; `image` names
one figure and `images` several.

### 3.3 Limits

Writers SHOULD stay within these, and readers MAY refuse what exceeds
them: an editorial of 20,000 characters and a model answer of 8,000; 26
options; 4 stem figures; 24 tags of 48 characters; 8 topic paths of 1–4
names, each name up to 200 characters; figures of PNG, JPEG or WebP up
to 1.5 MiB (1,572,864 bytes) each.

### 3.4 Parameterised questions

A question MAY be a template whose numbers change per attempt.
`variables` is a list of at most 12 definitions `{ name, kind, … }`,
with `kind` one of `int` (`min`, `max`, optional `step`), `decimal`
(`min`, `max`, `places`), `choice` (`values`), `name` (`gender`:
`any`, `female`, `male`) and `formula` (`formula`). `constraints` are
formulas every draw must satisfy. `[[expr]]` and `[[expr:places]]` in
the stem, options and editorial are replaced by each draw's values. A
`numeric` template gives `answer_formula` instead of `answer`, optionally
rounded to `answer_places` (0–6) before the tolerance applies.

### 3.5 Word limits

`word_limit` states the length the paper expects ("answer in about 40
words"). It is soft: readers that deliver questions SHOULD show it with a
live word count and MUST NOT refuse or truncate a longer answer. A word
is a run of non-space characters holding at least one letter or digit.
Only a rubric's `word_limit` rule (section 4.2) turns it into marks.

## 4. Rubrics

A rubric splits a written answer's marks into narrow judgments
(criteria) and combines them with deterministic rules.

```json
{
  "criteria": [
    { "key": "law", "label": "States the law", "marks": 1,
      "config": { "kind": "noul", "statement": "The answer states that current is proportional to potential difference." } },
    { "key": "conditions", "label": "Names the condition", "marks": 1,
      "config": { "kind": "noul", "statement": "The answer says the temperature stays the same." } }
  ],
  "rules": [ { "rule": "sum", "of": ["law", "conditions"] } ]
}
```

### 4.1 Criteria

A rubric has one to ten criteria. Each has a unique, non-blank `key` of
at most 64 characters, a `label`, whole `marks` from 0 to 1000, an
optional `prompt`, and a `config`:

- `{ "kind": "noul", "statement", "true_desc"?, "false_desc"? }`: a yes/no
  judgment; full marks when the statement holds.
- `{ "kind": "score", "levels": [{ "label", "description" }] }`: ordered
  levels, from none to full, two to ten of them.
- `{ "kind": "choice", "options": [{ "name", "description", "marks" }] }`:
  the answer falls into one named bucket.

### 4.2 Rules

At most eight rules, applied in order:

- `{ "rule": "sum", "of": [keys] }`: the total is the sum of these
  criteria. At most one; without it the total is the sum of all criteria.
- `{ "rule": "cap", "when": { "criterion", "equals" }, "max" }`: when the
  criterion's outcome equals the value (`true`/`false` for `noul`, a
  bucket name for `choice`, a level index for `score`), the total is at
  most `max`.
- `{ "rule": "route_review", "threshold" }`: a judgment below this
  confidence (0–1) sends the answer to a person.
- `{ "rule": "word_limit", "every", "deduct", "max" }`: take `deduct`
  marks for every full `every` words beyond the question's `word_limit`,
  `max` at most, never below zero; nothing when the question has no limit.
  At most one.

## 5. Versioning

`version` is `"MAJOR.MINOR"`.

- A new MINOR version only adds optional fields or entries. A file of
  1.0 is a valid file of every later 1.x.
- A new MAJOR version may change or remove anything.
- A reader MUST refuse a file whose MAJOR it does not know.
- A reader MUST read a file of a later MINOR of a MAJOR it knows, ignoring
  fields and entries it does not know, and SHOULD say that it did.
- A reader MAY refuse unknown fields in a file of a version it fully
  knows, to catch typing mistakes.
- Fields whose names start with `x-` are private extensions. Readers that
  do not know them ignore them, in any version.

Each version is published with a JSON Schema in `schema/`.

## 6. Reading safely

A QBF file is untrusted input. Readers MUST refuse entry names that break
section 1.3, and SHOULD bound the number of entries, each entry's
uncompressed size (never trusting the declared size) and the total, so a
small file cannot unpack into a very large one.

## 7. Changes

- 1.0 (2026-12-11): first version. The question format is
  `edbie.questions/v1` as EdBie exported it on this date, plus
  `word_limit` and the `word_limit` rule.
