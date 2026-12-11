#!/usr/bin/env python3
"""Word-level differences between two independent transcripts of one Hindi paper.

    python3 tools/hi_diff.py A/clean.txt B/clean.txt
    python3 tools/hi_diff.py --draft A/clean.txt B/clean.txt   # B = tools/shree2u.py output

--draft removes the converter's known noise from B (cover page and instructions before the first
question, page footers, bare marks, table pipes and roman numerals of A, its doubled-letter and
split-vowel spellings), so that what is left are real reading differences. Every one left must be
settled on the page: a dropped word ("से") hides easily among 100 noise lines without this.

Prints one block per disagreement: the line of A it falls in (with its question number), A's
words and B's words. Spacing before a danda and markup (<u>, [marks]) are ignored, so only real
reading differences are listed. Questions A writes as "SAME AS" are skipped. A resolver checks each block on the page image and fixes A.
"""
import difflib, re, sys, unicodedata


DRAFT_FIX = [("शब्ददों", "शब्दों"), ("शब्दद", "शब्द"), ("एे", "ऐ"), ("आॉ", "ऑ"), ("ाॅ", "ॉ"), ("पाठ्यय", "पाठ्य"),
             ("डिब्दबे", "डिब्बे"), ("ंं", "ं"), ("ददों", "दों")]


def words(path, draft=False):
    out = []
    started = not draft
    qn = "?"
    for ln, line in enumerate(open(path, encoding="utf-8"), 1):
        m = re.match(r"\s*(\d+)\.\s", line) if draft else re.match(r"(\d+)\.\s", line)
        if draft and not started:
            if m and m.group(1) == "1" and not re.search("प्रश्न-पत्र में|निर्देश", line):
                started = True
            else:
                continue
        if m:
            qn = m.group(1)
        if draft:
            for x, y in DRAFT_FIX:
                line = line.replace(x, y)
            line = re.sub(r"\S*\d/\d/\d\S*\s+\d*\s*Page\s+\d+(\s+P\.T\.O\.)?", " ", line)
            line = re.sub(r"\b\d+\s*[×x]\s*\d+\s*=\s*\d+\b|^\s*\d+\s*$|\s\d{1,2}\s*$", " ", line)
            line = re.sub(r"(?<![\u0900-\u097F(])\(?(खखख|खख|खत|ख)\)?(?=[.,\s]|$)", " ", line)
            line = re.sub(r"\b\d{2}\s*=\s*\d+\b|[·●]", " ", line)
        else:
            line = re.sub(r"\|(\s*-+\s*\|)+|\||[·●]|\b\d+\s*[×x]\s*\d+\s*=\s*\d+\b", " ", line)  # tables, bullets, marks: layout
        line = unicodedata.normalize("NFC", re.sub("[\u200b-\u200d\ufeff]", "", line))
        line = re.sub(r"<[^>]+>|\[[^\]]*\]|\(रेखांकित:[^)]*\)", " ", line)
        line = line.translate(str.maketrans("‘’“”–—•", "''\"\"--*")).replace("''", '"')
        line = re.sub(r"^(\s*)[-*](\s)", r"\1*\2", line)
        line = line.replace("।।", "॥").replace(" ः", ":")
        line = line.replace("ः", ":")  # visarga and colon look alike in print: compare them as one
        line = re.sub(r"^\s*[*•●▪-]\s+", "", line)
        line = re.sub(r"_{3,}", "________", line)  # blank length is layout
        if re.match(r"\s*(खंड|खण्ड)", line) or re.fullmatch(r"\s*\((अपठित|व्यावहारिक|पाठ्य|रचनात्मक)[^)]*\)\s*(\(\d+\)|\[\d+\]|\d+)?\s*", line):
            continue  # section headings
        line = re.sub(r"\s+([।॥?!,:;])", r"\1", line)
        line = re.sub(r"(['\"])\s+", r"\1", line)  # space after an opening quote is layout
        for w in line.split():
            if draft or True:
                if re.fullmatch(r"\(?(I{1,3}|IV|V)[.)]?", w):
                    continue  # roman numerals: the converter garbles them
            out.append((w, ln, qn))
    return out


args = sys.argv[1:]
draft = args[0] == "--draft"
if draft:
    args = args[1:]
a, b = words(args[0]), words(args[1], draft)
# Questions A gives as "N. SAME AS <set> Q M" were checked against the earlier set's transcript:
# leave them out of both sides.
same = {q for w, ln, q in a if w == "SAME"}
a = [t for t in a if t[2] not in same]
b = [t for t in b if t[2] not in same]
sm = difflib.SequenceMatcher(None, [w for w, *_ in a], [w for w, *_ in b], autojunk=False)
n = 0
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        continue
    n += 1
    ln, qn = (a[i1][1], a[i1][2]) if i1 < len(a) else (a[-1][1], a[-1][2])
    print(f"Q{qn} line {ln}: A «{' '.join(w for w, *_ in a[i1:i2])}»  B «{' '.join(w for w, *_ in b[j1:j2])}»")
print(f"{n} differences; similarity {sm.ratio():.4f}", file=sys.stderr)
