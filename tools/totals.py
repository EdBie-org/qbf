"""Per set: questions, distinct numbers, gaps and total marks.

    python3 tools/totals.py <paper.json> "<year>"      # e.g. "2025", "2024 Compartment"

Internal choices count once: alternatives are grouped by label, so
23(a)/23(b), 37(c)(i)/37(c)(ii), 36(b)(i)/36(b)(ii) and 5/5(OR) each add
one alternative's marks. A full board paper totals 80 (2022 Term 2: 40).
"""
import json
import re
import sys


def group(label, labels):
    if label.endswith("(OR)"):
        return label[:-4]
    if label + "(OR)" in labels:
        return label
    return re.sub(r"\([^()]*\)$", "", label)


def main(path, year):
    d = json.load(open(path))
    sets = sorted({t.split(" Set ")[1] for q in d["questions"] for t in q["tags"] if t.startswith(f"Board {year} Set ")})
    for s in sets:
        rows = []
        for q in d["questions"]:
            lab = [t for t in q["tags"] if t.startswith(f"{year} Set {s} Q ")]
            if lab:
                rows.append((lab[0].split(" Q ")[1], q["marks"], "Internal choice" in q["tags"]))
        nums = {int(re.match(r"\d+", l).group()) for l, _, _ in rows}
        choice = {l for l, _, c in rows if c}
        marks, groups = 0, {}
        for l, m, c in rows:
            if c:
                groups[group(l, choice)] = max(groups.get(group(l, choice), 0), m)
            else:
                marks += m
        marks += sum(groups.values())
        print(s, len(rows), len(nums), sorted(set(range(1, max(nums) + 1)) - nums), marks)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
