"""List questions whose stem points at a picture but carry no image.

    python3 tools/figrefs.py <bank.qbf | questions.json | folder> ...

A stem that says "shown below", "given figure", "observe the picture" and
the like must show that picture. Questions that ask the student to draw
("draw a figure") are not flagged.
"""
import re
import sys

from qbf.load import load_questions
REF = re.compile(r"((given|following|adjoining|above|below) (figure|diagram|picture|graph|photo)|(figure|diagram|picture|graph|photo)s? (is |are )?(given|shown) (below|above)|observe the (picture|figure|graph|diagram|pattern)|shown below|in the figure|as shown in|one of (them|which) is shown)", re.I)


def flagged(questions):
    for q in questions:
        stem = q.get("stem", "")
        if "|---" in stem or "| --- |" in stem:
            continue  # the "given below" is the table in the stem
        if REF.search(stem) and not q.get("images") and not any(o.get("image") for o in q.get("options", [])):
            yield q


def main(paths):
    n = 0
    for q in flagged(load_questions(paths)):
        n += 1
        label = next((t for t in q.get("tags", []) if " Q " in t), "?")
        print(f"{label}: {REF.search(q['stem']).group(0)!r} — {q['stem'][:80]!r}")
    print(f"{n} questions refer to a picture they do not show")


if __name__ == "__main__":
    main(sys.argv[1:])
