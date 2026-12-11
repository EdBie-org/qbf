#!/usr/bin/env python3
"""Read MCQ keys from a coloured online-paper printout (GATE 2015-style "Options :" blocks).

    python3 tools/tcs_mcq_colour.py <paper.pdf> <first-page> <last-page>

The printout marks the correct option green (tick) and the others red (cross). For every
"Options :" word in the text layer (pdftotext -bbox) it looks below it on a 110 dpi render,
groups the coloured option rows top to bottom, and reports the row that is green, as
"<question number> <letter>", the question number taken from the nearest "Question Number : n"
above. Rows it cannot settle are printed as "<n> ?" (read those by eye). NAT answers are images
and are not read here.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

DPI = 110


def words(pdf, page):
    xml = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"],
                         capture_output=True, text=True).stdout
    return [(float(m.group(2)), float(m.group(1)), m.group(3)) for m in
            re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="[\d.]+">([^<]*)</word>', xml)]


def main(pdf, first, last):
    out = []
    tmp = Path(tempfile.mkdtemp())
    for page in range(first, last + 1):
        ws = words(pdf, page)
        qpos = [(y, int(ws[i + 3][2])) for i, (y, x, w) in enumerate(ws)
                if w == "Question" and i + 3 < len(ws) and ws[i + 1][2] == "Number" and ws[i + 3][2].isdigit()]
        opts = [y for y, x, w in ws if w == "Options"]
        if not opts:
            continue
        subprocess.run(["pdftoppm", "-r", str(DPI), "-png", "-singlefile", "-f", str(page), "-l", str(page), pdf,
                        str(tmp / "p")], check=True)
        a = np.asarray(Image.open(tmp / "p.png").convert("RGB")).astype(int)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        green = (g > 110) & (r < 110) & (b < 110) & (g - r > 40)
        red = (r > 150) & (g < 110) & (b < 110)
        k = DPI / 72
        for y in opts:
            above = [n for qy, n in qpos if qy < y]
            n = above[-1] if above else None
            if n is None:  # question header on the previous page
                n = out[-1][0] + 1 if out else None
            top = int(y * k) + 12
            bot = min(a.shape[0], top + 150)
            rows = np.where((green | red)[top:bot, :250].any(axis=1))[0]
            # group coloured scan lines into option rows
            groups, cur = [], []
            for yy in rows:
                if cur and yy - cur[-1] > 4:
                    groups.append(cur); cur = []
                cur.append(yy)
            if cur:
                groups.append(cur)
            groups = groups[:4]
            gi = [i for i, gr in enumerate(groups) if green[top + gr[0]:top + gr[-1] + 1, :250].sum() > 15]
            out.append((n, "ABCD"[gi[0]] if len(groups) == 4 and len(gi) == 1 else "?"))
    for n, key in out:
        print(n, key)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
