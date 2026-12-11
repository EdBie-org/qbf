"""List questions that appear in more than one paper, word for word.

    python3 tools/dupes.py <bank.qbf | questions.json | folder> ...

Board papers repeat questions across years (a set's own repeats are already
merged by SAME_AS). Two entries count as the same question when the type,
stem, options (with the key), marks and figures are identical after
typesetting is normalised (spacing, \\text{cosec} vs \\operatorname{cosec},
a trailing full stop); anything that differs, even one number, is a
different question. Prints each group with its paper tags.
"""

import collections
import re
import sys

from qbf.load import load_questions


def key(q):
    def norm(s):
        # Same question despite typesetting: spacing, \text/\operatorname
        # wrappers, \, thin spaces, trailing punctuation and case.
        s = re.sub(r"\\(?:text|operatorname|mathrm)\{([^}]*)\}", r"\1", s or "")
        s = re.sub(r"\\[,;!]", "", s)
        s = re.sub(r"\s+", "", s)
        return s.rstrip(".:?").lower()
    options = tuple((norm(o.get("body")), bool(o.get("correct")), o.get("image")) for o in q.get("options", []))
    return (q["type"], norm(q["stem"]), options, q["marks"], tuple(q.get("images", [])))


def papers(q):
    return [t for t in q["tags"] if re.match(r"\d{4}( Compartment)? Set .* Q ", t)]


def main(paths):
    groups = collections.defaultdict(list)
    total = 0
    for q in load_questions(paths):
        total += 1
        groups[key(q)].append(q)
    repeats = [g for g in groups.values() if len(g) > 1]
    for g in repeats:
        print(f"{len(g)}x {g[0]['stem'][:70]!r}")
        for q in g:
            print("    " + ", ".join(papers(q)[:4]))
    extra = sum(len(g) - 1 for g in repeats)
    print(f"{total} questions; {len(repeats)} repeated word for word; {extra} extra copies")


if __name__ == "__main__":
    main(sys.argv[1:])
