#!/usr/bin/env python3
"""Flag FIGURE lines whose page does not hold their question.

    python3 tools/figpage_check.py <clean.txt> <paper.pdf> [--offset N]

A figure normally sits on the page where its question is printed, or on the next page.
From the PDF's text layer the script collects, per page, the printed question numbers
("Q.12", "Q. 12", "Question Number : 12"); a FIGURE line of transcript question n is fine
when n (or n - offset, for papers whose subject section restarts at 1 and is written +10)
appears on the figure's page or the page before. Papers without a text layer are skipped.
"""
import re
import subprocess
import sys


def box(line):
    m = re.search(r"\[FIGURE page \d+: (\d+),(\d+),(\d+),(\d+)", line)
    return tuple(int(v) * 72 / 110 for v in m.groups())  # 110-dpi pixels -> PDF points


def text_words(pdf, page, b):
    xml = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"],
                         capture_output=True, text=True).stdout
    n = 0
    for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<', xml):
        x0, y0, x1, y1 = map(float, m.groups()[:4])
        if x0 >= b[0] and x1 <= b[2] and y0 >= b[1] and y1 <= b[3] and len(m.group(5)) > 2:
            n += 1
    return n


def main(clean, pdf, offset):
    n_pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    nums = {}
    for p in range(1, n_pages + 1):
        t = subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), pdf, "-"], capture_output=True, text=True).stdout
        nums[p] = {int(x) for x in re.findall(r"(?:Q\.\s?|Question Number\s*:\s*)(\d{1,2})\b", t)}
    if not any(nums.values()):
        print(f"{clean}: no text layer, skipped"); return
    q, bad = None, []
    for line in open(clean):
        h = re.match(r"^Q\.(\d+) ", line)
        if h:
            q = int(h.group(1))
        f = re.search(r"\[FIGURE page (\d+):", line)
        if f and q:
            p = int(f.group(1))
            want = {q, q - offset} if offset else {q}
            here = want & nums.get(p, set())
            prev = nums.get(p - 1, set())
            carried = want & prev and max(prev) in want  # last question of the previous page runs on
            if not (here or carried):
                bad.append((q, p, "page"))
            # a figure box should not be a block of running text
            words = text_words(pdf, p, box(line))
            if words > 40:
                bad.append((q, p, f"{words} words in box"))
    print(f"{clean}: {'OK' if not bad else 'CHECK ' + str(bad)}")


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], int(a[a.index("--offset") + 1]) if "--offset" in a else 0)
