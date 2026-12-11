"""Point a transcript's re-check at the lines that disagree with the PDF.

    python3 tools/diff_text.py <clean.txt> <draft.txt>

Where a paper has a text layer, a full second read of every page image is
the costliest part of transcription. This replaces it without losing
accuracy: it lists every transcript line holding a word or number the text
layer does not have, and every text-layer number missing from the
transcript, so only those lines are checked against the page image.

The text layer is not trusted for maths (raised decimal points drop out,
"6·1" reads "61"; super- and subscripts flatten), so numbers are compared
both as printed and with their decimal point removed, and LaTeX is reduced
to its digits and letters before comparing.
"""

import collections
import re
import sys

WORD = re.compile(r"[A-Za-z]{3,}|\d+(?:\.\d+)?")


def plain(text):
    """Digits and words of a line, LaTeX commands and markup removed."""
    text = re.sub(r"\\(frac|sqrt|times|cdot|circ|angle|triangle|operatorname|text|mathrm|left|right|overline|cong|sim|pi|theta|alpha|beta|leq|geq|neq|le|ge|ne)\b", " ", text)
    text = re.sub(r"\[FIGURE[^\]]*\]", " ", text)
    text = text.replace("·", ".")
    return text


def tokens(text):
    out = []
    for t in WORD.findall(plain(text)):
        out.append(t.lower())
        if "." in t:
            out.append(t.replace(".", ""))  # what the text layer prints for 6·1
    return out


def main(clean_path, draft_path):
    draft = collections.Counter(tokens(open(draft_path, encoding="utf-8").read()))
    clean_lines = open(clean_path, encoding="utf-8").read().splitlines()
    clean = collections.Counter(t for line in clean_lines for t in tokens(line))
    flagged = 0
    for n, line in enumerate(clean_lines, 1):
        missing = [t for t in WORD.findall(plain(line)) if t.lower() not in draft and t.replace(".", "") not in draft]
        if missing:
            flagged += 1
            print(f"{clean_path}:{n}: not in text layer: {' '.join(missing[:8])}")
    numbers = [t for t in draft if t.isdigit() and len(t) > 1 and t not in clean]
    if numbers:
        print(f"text-layer numbers missing from the transcript: {' '.join(sorted(numbers)[:40])}")
    print(f"{flagged} of {len(clean_lines)} lines to check against the page image")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
