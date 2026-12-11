# Transcription brief (template)

Fill in the parts in angle brackets. Give this to a person or a
vision-capable model together with a folder made by
`tools/render_paper.py`.

Produce a clean transcript of ONE paper: <exam, subject, year, set>.

Folder D:
- `D/p-NN.png`: the pages at 110 dpi. Read every page image, starting
  after the instructions. If the paper alternates languages page by page,
  use only the <language> pages.
- `D/draft.txt`, if present: the PDF's text layer. A starting point only;
  the page images are the authority.

Expect <the paper's structure: sections, question numbers, marks per
section>. Report the actual structure if it differs.

Write `D/clean.txt` in exactly this layout:

    SECTION A
    1. Question stem on one line (join wrapped lines) [1]
    (a) option text
    (b) option text
    SECTION B
    21. (a) ... [2]
    OR
    (b) ...

Rules:
- Each question starts on a new line with "N. "; options each on their own
  line in the paper's own letters; sub-parts "(i)" on their own lines;
  "OR" on its own line between internal choices.
- Append the printed marks as " [m]" where they are printed.
- Exact wording, including the paper's errors.
- All mathematics in LaTeX inside `$...$`; single letters naming points,
  lines and variables too. Units outside the maths: "$14$ cm". Check every
  exponent, sign, fraction and root against the image. Write a raised
  decimal point as an ordinary point.
- Tables as Markdown tables.
- Every figure: `[FIGURE page P: x0,y0,x1,y1 — short description with
  every label and measurement]`, the box in pixels of the 110 dpi image,
  about 10 px generous but excluding neighbouring text and margin marks.
  Picture options: one FIGURE line per option after its letter.
- Skip headers, footers, QR codes, page numbers.

Check, without a second full read:
- With `draft.txt`: run `python3 tools/diff_text.py D/clean.txt D/draft.txt`
  and re-check only the lines it lists, plus every maths expression.
- Without it: mark each reading you are unsure of with "[?]" as you go,
  then zoom into each and remove the mark.
- Confirm the questions run 1..N with a script.

Save `clean.txt` the moment it is written.

Reply briefly: the file path, the question count, figures (question,
page), and anything unclear or that looks like a printing error.
