#!/usr/bin/env python3
"""JAM key tables printed as "Q. No. / KEY" pairs (2017, 2019, 2021) -> CSV for tools/gate_keys.py.

    python3 tools/jam_key_pairs.py <key.pdf> <out.csv>

Reads the PDF's text layer: tokens split on runs of spaces, taken as (question number, key)
pairs. JAM papers are Q.1-60: MCQ 1-30 (1 mark for 1-10, 2 for 11-30), MSQ 31-40 (2),
NAT 41-60 (1 for 41-50, 2 for 51-60): type and marks follow that rule (the key itself prints
neither). A lone number in a NAT key ("6.625") becomes "6.625 to 6.625". The script refuses a
table that is not exactly 60 consecutive numbers, or a key that does not fit its question's type.
"""
import csv
import re
import subprocess
import sys


def kind(n):
    return "MCQ" if n <= 30 else "MSQ" if n <= 40 else "NAT"


def marks(n):
    return 1 if n <= 10 or 41 <= n <= 50 else 2


def read(pdf):
    text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    keys = {}
    for line in text.splitlines():
        toks = [t.strip() for t in re.split(r"\s{2,}", line.strip()) if t.strip()]
        if len(toks) < 2 or not re.fullmatch(r"\d{1,2}", toks[0]):
            continue
        for i in range(0, len(toks) - 1, 2):
            if re.fullmatch(r"\d{1,2}", toks[i]):
                keys[int(toks[i])] = toks[i + 1]
    if sorted(keys) != list(range(1, 61)):
        sys.exit(f"{pdf}: numbers {sorted(keys)} are not 1..60")
    return keys


def main(pdf, out):
    keys = read(pdf)
    rows = []
    for n in range(1, 61):
        k, t = re.sub(r",\s*", ",", keys[n]), kind(n)
        if re.fullmatch(r"(?i)marks to all|MTA", k):
            k = "MTA"
        if t == "NAT" and re.fullmatch(r"-?[\d.]+", k):
            k = f"{k} to {k}"
        if k == "MTA":
            pass
        elif t == "MCQ" and not re.fullmatch(r"[A-D]( or [A-D])?", k):
            sys.exit(f"Q{n}: MCQ key {k!r}")
        elif t == "MSQ" and not re.fullmatch(r"[A-D](,[A-D])*( or [A-D](,[A-D])*)?", k):
            sys.exit(f"Q{n}: MSQ key {k!r}")
        elif t == "NAT" and not re.fullmatch(r"-?[\d.]+ to -?[\d.]+.*", k):
            sys.exit(f"Q{n}: NAT key {k!r}")
        rows.append([n, "", t, "PH", k.replace(",", ";"), marks(n)])
    with open(out, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    print(f"{out}: 60 rows, {sum(r[5] for r in rows)} marks")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
