#!/usr/bin/env python3
"""Match the questions of one set of a sitting against another set.

    python3 tools/match_sets.py <base.pdf|.txt> <other.pdf|.txt>

Sets of one sitting reuse most questions under other numbers. For each
question number of <other>, prints the most similar question of <base>
with a similarity score (0-1) and whether the MCQ options are the same
set and in the same order. Text-layer PDFs only; English lines only
(bilingual papers interleave Hindi); a scanned set is matched from its
transcript (.txt). The result is a starting point:
confirm every pairing by reading both questions before authoring.
"""
import difflib, re, subprocess, sys

HINDI = re.compile(r"[ऀ-ॿ]")
QNUM = re.compile(r"^\s{0,8}(\d{1,2})\.(?:\s+(.*)|\s*$)")  # a number may stand alone above a figure
OPTION = re.compile(r"\(([A-Da-d])\)\s+(.+?)(?=\s{3,}\([A-Da-d]\)|$)")
NOISE = re.compile(r"^\s*\*\d+/\d+/\d+\*|P\.T\.O|ECNEICS|^\s*#\s*$")


def questions(pdf):
    # Scanned papers are transcribed first (page renders read by hand) into
    # a .txt in the same layout; text-layer PDFs are read directly.
    if pdf.endswith(".txt"):
        text = open(pdf, encoding="utf-8").read()
    else:
        text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    # Bilingual papers whose Hindi font has no text mapping lose the
    # Devanagari but keep the numbers, so a question can appear twice (Hindi
    # block, English block). Keep every block per number; use the one with
    # the most Latin letters.
    blocks, current, expected = {}, None, 1
    for line in text.splitlines():
        if HINDI.search(line) or NOISE.search(line) or not line.strip():
            continue
        m = QNUM.match(line)
        if m and (int(m.group(1)) == expected or (current and current - 8 <= int(m.group(1)) <= current + 1)):
            current = int(m.group(1))
            expected = max(expected, current + 1)
            blocks.setdefault(current, []).append([m.group(2) or ""])
        elif current is not None:
            blocks[current][-1].append(line)
    latin = lambda b: len(re.findall(r"[A-Za-z]", " ".join(b)))
    return {n: max(bs, key=latin) for n, bs in blocks.items()}


def normalise(lines):
    return re.sub(r"\s+", " ", " ".join(lines)).strip().lower()


def options(lines):
    opts = []
    for line in lines:
        opts += [o.strip().lower() for _, o in OPTION.findall(line.strip())]
    return opts


def main(base_pdf, other_pdf):
    base, other = questions(base_pdf), questions(other_pdf)
    base_text = {n: normalise(v) for n, v in base.items()}
    for n, lines in other.items():
        text = normalise(lines)
        score, best = max((difflib.SequenceMatcher(None, text, t).ratio(), m) for m, t in base_text.items())
        ours, theirs = options(lines), options(base[best])
        note = ""
        if ours or theirs:
            note = "same options, same order" if ours == theirs else \
                "same options, reordered" if sorted(ours) == sorted(theirs) else "options differ"
        flag = "SAME" if score >= 0.9 else "close" if score >= 0.6 else "new"
        print(f"Q {n:>2} -> base Q {best:>2}  {score:.2f} {flag:5} {note}  | {text[:70]}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
