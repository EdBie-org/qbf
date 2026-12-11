#!/usr/bin/env python3
"""Parse a GATE answer key into JSON.

    python3 tools/gate_keys.py <Keys.pdf | key.csv> [out.json]

Text-layer key tables (2020-2026):
    Q. No.  Session  Question Type  Section  Key/Range  Marks
       19      3          MSQ         CS-1     A;C;D      1
       58      3          NAT         CS-1  4.24 to 4.26  2
Scanned key tables (2019, 2021) are read off the page images into a CSV, one
line per question: n,session,type,section,key,marks (e.g. 58,3,NAT,CS,4.24 to 4.26,2).

Each row becomes {"n", "type": mcq|msq|numeric, "section", "key", "marks"}:
mcq key "B", msq key ["A","C","D"] (";" or "," between letters), numeric key [low, high].
A row whose key is not a letter set or a range (MTA, "A;C;D or C;D") is kept with
"key": null and "note": the printed text; the generator drops it.
Papers that number General Aptitude 1-10 and the subject 1-55 separately (2014-2021):
the subject rows are renumbered +10 so the paper runs 1..65 (the transcript numbers the
same way). Papers numbered straight through keep their numbers (2012: GA is Q56-65;
2017: the subject is Q1-55 and GA Q56-65). NAT keys: "a to b", "a : b" (2016) or a
lone value (2017).
The parser refuses a table whose numbers do not run 1..N, so a lost row fails loudly.
"""
import csv
import json
import re
import subprocess
import sys

TYPES = {"MCQ": "mcq", "MSQ": "msq", "NAT": "numeric"}
ROW = re.compile(r"^\s*(\d+)\s+(\d+\s+)?(MCQ|MSQ|NAT)\s+(\S+)\s+(.+?)\s+(\d+)\s*$")
# JAM 2026: "Question No.  Subject  Question Type  Answer Key/Range  Mark(s)" (no session, subject as section)
JAMROW = re.compile(r"^\s*(\d+)\s+([A-Z]{2})\s+(MCQ|MSQ|NAT)\s+(.+?)\s+(\d+)\s*$")


def make_row(n, kind, section, key, marks):
    row = {"n": int(n), "type": TYPES[kind], "section": section, "marks": int(marks)}
    key = key.strip().replace("\u2010", "-").replace("\u2212", "-").replace("\u2013", "-")  # typeset hyphen/minus
    if kind == "MSQ":
        key = re.sub(r"\s*[,;]\s*", ";", key)  # "B, C, D" and "B;C;D"
    if kind == "MCQ" and re.fullmatch(r"[A-D]", key):
        row["key"] = key
    elif kind == "MSQ" and re.fullmatch(r"[A-D](;[A-D])*", key):
        row["key"] = key.split(";")
    elif kind == "NAT" and (r := re.fullmatch(r"(-?[\d.]+)(?:\s*(?:to|:)\s*(-?[\d.]+))?", key, re.I)):
        low = float(r.group(1))
        high = float(r.group(2)) if r.group(2) else low  # 2016 "a : b"; 2017 a lone value
        if low > high:
            sys.exit(f"Q {n}: range {key} runs backwards")
        row["key"] = [low, high]
    else:
        row["key"], row["note"] = None, key
    return row


def read_rows(path):
    if path.endswith(".csv"):
        for rec in csv.reader(open(path)):
            if rec and rec[0].strip().isdigit():
                n, _session, kind, section, key, marks = [c.strip() for c in rec[:6]]
                yield n, kind.upper(), section, key, marks
        return
    text = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    for line in text.splitlines():
        m = ROW.match(line)
        if m:
            n, _, kind, section, key, marks = m.groups()
            yield n, kind, section, key, marks
        elif (j := JAMROW.match(line)):
            n, section, kind, key, marks = j.groups()
            yield n, kind, section, key, marks


def parse(path):
    rows = [make_row(*r) for r in read_rows(path)]
    cs = [r for r in rows if not r["section"].startswith("GA")]
    ga = [r["n"] for r in rows if r["section"].startswith("GA")]
    # GA printed Q.1-10 and the subject restarting at Q.1 (2014-2021): subject +10.
    # Papers numbering straight through (2012: GA 56-65; 2017: subject 1-55 then GA 56-65) keep theirs.
    if cs and cs[0]["n"] == 1 and ga == list(range(1, 11)):
        for r in cs:
            r["n"] += 10
    numbers = [r["n"] for r in rows]
    if numbers != list(range(1, len(rows) + 1)):
        sys.exit(f"{path}: question numbers do not run 1..N: {numbers}")
    return rows


if __name__ == "__main__":
    rows = parse(sys.argv[1])
    out = json.dumps(rows, indent=1)
    if len(sys.argv) > 2:
        open(sys.argv[2], "w").write(out + "\n")
    else:
        print(out)
    marks = sum(r["marks"] for r in rows)
    odd = [r for r in rows if r["key"] is None]
    print(f"{len(rows)} questions, {marks} marks, {len(odd)} without a key {[(r['n'], r['note']) for r in odd]}", file=sys.stderr)
