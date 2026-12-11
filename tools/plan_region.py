#!/usr/bin/env python3
"""Which questions of a region's later sets need no transcription.

    python3 tools/plan_region.py <set1.pdf> <set2.pdf> [<set3.pdf> ...]

Text-layer papers only. A question of set k is skipped when its English
text layer (stem and options, whitespace and case folded) is identical to
a question of an earlier set of the region; it is then transcribed once,
from that earlier set, and the transcript of set k carries only the line
"N. SAME AS <set> Q M". Near matches (a changed number, a changed option)
are always transcribed. Prints one line per later set:

    55/1/2 skip 4=55/1/1:10 8=55/1/1:2 ...
"""
import re
import sys

from match_sets import normalise, questions

CODE = re.compile(r"(\d{2,3})[-_ ]([0-9A-Z]+)[-_ ](\d)\D*\.pdf$", re.I)


def code(path):
    m = CODE.search(re.sub(r"^.*/(\d{4}-\d_)?", "", path))
    return "/".join(m.groups()) if m else path


def main(paths):
    seen = {}  # normalised text -> (set, number) where it is first transcribed
    for i, path in enumerate(paths):
        qs = questions(path)
        skips = []
        for n in sorted(qs):
            text = normalise(qs[n])
            if len(text) < 40:  # too little English text to trust
                continue
            if text in seen and i:
                skips.append(f"{n}={seen[text][0]}:{seen[text][1]}")
            else:
                seen.setdefault(text, (code(path), n))
        if i:
            print(code(path), "questions", len(qs), "skip", len(skips), " ".join(skips))
        else:
            print(code(path), "questions", len(qs), "(base)")


if __name__ == "__main__":
    main(sys.argv[1:])
