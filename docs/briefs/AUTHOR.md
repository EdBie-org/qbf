# Authoring brief (template)

Fill in the parts in angle brackets.

Turn the transcript(s) of <paper> and its official <answer key / marking
scheme> into `questions.json` (QBF 1.0, see `spec/QBF-1.0.md`), with
figures in `images/`.

Ground rules:
- Answers come from the official key or scheme only. If you believe an
  official answer is wrong, keep it, explain the problem in `editorial`,
  and list it in your report.
- Every question once: where several sets share a question, author it
  under the first set and add the other sets' source tags.

For each question:
- `type`, `stem` (exact paper wording, maths in `$...$`, sub-parts
  separated by a blank line), `marks`, `difficulty` (leave `medium` unless
  you have evidence).
- `tags`: the paper and question number, e.g. "<Body> <year>",
  "<year> Set <code> Q <n>"; "Internal choice" for alternatives.
- `topics`: "<Subject> > <Chapter>" from <the syllabus list>.
- Choice questions: `options` with the key's `correct` marks.
- Numeric questions: `answer`, and `tolerance_percent` from the key's
  accepted range.
- Written questions: a `rubric` translated from the scheme (see "Rubrics
  for written answers" in docs/METHOD.md), `word_limit` where the paper
  states a length, and `editorial` with the scheme's worked answer.
- Figures: crop with `tools/crop.py` from the transcript's boxes and look
  at every crop.

Check:
- `qbf convert <folder> -o out.qbf --title "<title>"` must report no
  problems.
- `python3 tools/totals.py questions.json "<year>"`: every set has its full
  question count, no gaps, and the paper's total marks.

Report briefly: files written, question count, the sets each question
appears in, every editorial note, and anything you were unsure of.
