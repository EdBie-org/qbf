#!/usr/bin/env python3
"""Shrink FIGURE boxes that swallowed a line of neighbouring text at their top or bottom.

    python3 tools/trim_box.py <clean.txt> <page-image-dir> <Q> [<Q> ...]

For each named question's FIGURE lines it looks at the ink rows inside the box (110 dpi page
image p-NN.png), splits them into bands separated by blank gaps of >= 5 px, and drops a top or
bottom band that is text-line sized (<= 18 px tall) while a taller band (the figure) remains.
The box is rewritten in place, keeping a 6 px margin. Prints old -> new boxes.
"""
import re
import sys

import numpy as np
from PIL import Image


def bands(rows):
    out, cur = [], []
    for r in rows:
        if cur and r - cur[-1] >= 5:
            out.append((cur[0], cur[-1])); cur = []
        cur.append(r)
    if cur:
        out.append((cur[0], cur[-1]))
    return out


def main(clean, imgdir, qs):
    lines = open(clean).read().split("\n")
    q = None
    for i, line in enumerate(lines):
        h = re.match(r"^Q\.(\d+) ", line)
        q = h.group(1) if h else q
        m = re.search(r"\[FIGURE page (\d+): (\d+),(\d+),(\d+),(\d+)", line)
        if not m or q not in qs:
            continue
        p, x0, y0, x1, y1 = map(int, m.groups())
        a = np.asarray(Image.open(f"{imgdir}/p-{p:02d}.png").convert("L"))[y0:y1, x0:x1] < 150
        rows = np.where(a.any(axis=1))[0]
        b = bands(list(rows))
        while len(b) > 1 and b[0][1] - b[0][0] <= 18 and max(e - s for s, e in b[1:]) > 30:
            b = b[1:]
        while len(b) > 1 and b[-1][1] - b[-1][0] <= 18 and max(e - s for s, e in b[:-1]) > 30:
            b = b[:-1]
        ny0, ny1 = y0 + max(0, b[0][0] - 6), y0 + b[-1][1] + 6
        if (ny0, ny1) != (y0, y1):
            lines[i] = line.replace(f"{x0},{y0},{x1},{y1}", f"{x0},{ny0},{x1},{ny1}", 1)
            print(f"Q{q} p{p}: {x0},{y0},{x1},{y1} -> {x0},{ny0},{x1},{ny1}")
    open(clean, "w").write("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]))
