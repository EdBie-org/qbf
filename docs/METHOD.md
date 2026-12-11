# Building a question bank from exam papers

This is the method behind the tools in `tools/`. It turns official
question papers and their answer keys or marking schemes into a checked
`.qbf` bank. It was worked out on Indian board papers (CBSE Class X and
XII) and entrance examinations (GATE, IIT JAM): about 30,000 questions
with figures, keys and rubrics. The steps are the same for any exam.

The rule that matters most: **answers come only from the official key
or marking scheme, never from a guess.** Where you believe an official
answer is wrong, keep it, explain the problem in the `editorial`, and
flag it for a person to decide.

Requirements: Python 3.10+, poppler (`pdftotext`, `pdftoppm`,
`pdfimages`, `pdfinfo`), and `pip install ".[tools]"` from a checkout (Pillow, NumPy)
for the figure tools. No OCR model is needed.

## 1. Fetch

Keep each paper's official PDFs untouched in their own folder, with a
note of where and when each file came from and its SHA-256. Use the
examining body's own site, not a third-party copy.

## 2. Render and triage

```sh
python3 tools/render_paper.py paper.pdf work/p1/
```

This writes one 110 dpi image per page that carries question text, plus
`draft.txt`, the PDF's text layer, when the PDF has one. Bilingual papers
that alternate languages page by page keep only the pages of the
language you transcribe; cover and instruction pages are skipped.

Always read the page images, even when a text layer exists: text layers
drop raised decimal points ("6·1" becomes "61") and flatten
superscripts and subscripts, so numbers and maths cannot be trusted from
them.

## 3. Transcribe

One clean transcript per paper, written by a person or a vision-capable
language model reading the page images. A template brief is in
[`briefs/TRANSCRIBE.md`](briefs/TRANSCRIBE.md). The layout is plain text:
one question per line starting `N. `, options on their own lines, the
printed marks as ` [m]`, maths in LaTeX, figures as
`[FIGURE page P: x0,y0,x1,y1 — description]` boxes in pixels of the
110 dpi image.

Check the transcript without reading every page twice:

- **Papers with a text layer**:
  `python3 tools/diff_text.py clean.txt draft.txt` lists only the lines
  holding a word or number the text layer disagrees with. Re-check those
  lines, and every maths expression, against the image.
- **Scanned papers**: the transcriber marks each doubtful reading `[?]`
  while reading, then zooms into just those spots.
- `python3 tools/figpage_check.py clean.txt paper.pdf` flags figure boxes
  on a page that does not hold their question.

Save each transcript the moment it is written: re-reading a paper is the
most expensive step.

Legacy fonts: some Hindi papers are set in a pre-Unicode font whose text
layer is ASCII noise. `tools/shree2u.py` converts one such font
(SHREE-DEV-0708E) to a draft Unicode text, and `tools/hi_diff.py` diffs
two independent transcripts word by word, so the only differences left
are real reading differences.

## 4. Figures

```sh
pdftoppm -r 300 -png -f 7 -l 7 paper.pdf /tmp/page
python3 tools/crop.py "/tmp/page-*.png" images/q12.png 120 340 610 720
```

`crop.py` takes the transcript's box (110 dpi pixels), crops from the
300 dpi render, trims to the ink, keeps colour only where the figure
has it, and shrinks the file under 1.5 MiB (`tools/shrink.py`).
`tools/trim_box.py` shrinks boxes that swallowed a line of neighbouring
text. Look at every crop.

## 5. Author

Turn transcripts plus the official key into `questions.json`. A template
brief is in [`briefs/AUTHOR.md`](briefs/AUTHOR.md).

- **Choice questions**: the key marks the correct options. Assertion and
  reason questions keep the paper's standard four options.
- **Internal choices** ("OR"): each alternative is its own question,
  keeping the paper's labels, tagged as an internal choice.
- **Case-based questions**: one question per sub-part, with the shared
  passage and figure repeated at the start of each stem.
- **Tags** record where a question came from (`Board 2025`,
  `2025 Set 31/1/2 Q 14`); **topics** place it in the syllabus
  (`Science > Physics > Electricity`).

### Rubrics for written answers

A marking scheme lists value points. A QBF rubric turns them into narrow
judgments that a marker, human or model, can decide from the question,
the answer and one statement alone:

- one criterion per creditworthy decision, in whole marks, never more
  criteria than marks (pair half marks into whole ones), at most ten;
- each statement starts "The answer …", is true for an answer that earns
  the mark, and names what it must contain (a value with its unit, a
  name, an equation) and what is equivalent, in plain text;
- avoid words that cannot be judged: correct, clear, understanding,
  good working;
- a later step that uses an earlier result credits the student's own
  value too (follow-through), naming the expected value;
- gates are rules, not words: a `cap` with `max: 0` only where the whole
  question depends on one criterion;
- where the paper states a length ("in about 40 words"), set
  `word_limit`, and add a `word_limit` rule only if the examiner deducts
  for going over.

## 6. One question, once

Sets of one sitting reuse most questions, often renumbered, and papers
repeat questions across years. Author each question once and add the
source tags of every further set where it appears.

- `python3 tools/plan_region.py set1.pdf set2.pdf set3.pdf` lists which
  questions of later sets are word-for-word repeats and need no
  transcription.
- `python3 tools/match_sets.py set1.pdf set2.pdf` proposes pairs with a
  similarity score. Read every pair: sets often change only the numbers,
  and different numbers make a different question. Compare figures byte
  for byte (`pdfimages -png`, then `md5sum`).
- `python3 tools/dupes.py bank/` lists questions repeated word for word
  across a whole bank.

## 7. Check and package

- `python3 tools/totals.py questions.json "2025"` prints each set's
  question count, gaps in numbering and total marks.
- `python3 tools/figrefs.py bank/` lists stems that point at a picture
  ("shown below") but carry none.
- Exam-specific key readers: `tools/gate_keys.py` (GATE answer-key
  tables, text layer or a CSV read off scanned pages),
  `tools/jam_key_pairs.py` (IIT JAM "Q. No. / KEY" tables) and
  `tools/tcs_mcq_colour.py` (keys marked in colour on online-test
  printouts).

Then package and validate:

```sh
qbf convert chapter/ -o electricity.qbf --title "Class X Science: Electricity" --exam "CBSE Class X"
qbf validate electricity.qbf
```

## Lessons

- Reading the page image once, then checking only where the text layer
  disagrees, gave the same transcripts as two full readings at a fraction
  of the effort.
- Language models transcribed text-layer papers as accurately as larger
  models in trials; judgment work (matching sets, writing rubrics) gained
  most from the stronger models. Re-run a small trial before trusting a
  model on a new kind of paper.
- Write output as you go and save transcripts immediately, so a stopped
  run costs nothing already done.
