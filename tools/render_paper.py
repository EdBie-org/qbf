#!/usr/bin/env python3
"""Render a paper's English pages for transcription.

    python3 tools/render_paper.py <paper.pdf> <out-dir>

Writes <out-dir>/p-NN.png (110 dpi, NN = the PDF page number) for every
page that carries English question text, and <out-dir>/draft.txt, the
text layer of those pages (pdftotext -layout), when the PDF has one.
Bilingual CBSE papers alternate Hindi and English pages; a page is kept
when its text layer has at least 150 Latin letters. Pages before the
first numbered question (cover, instructions) are skipped.
Scanned papers (no text layer) get every page rendered: the transcriber
skips the Hindi ones by eye.
"""
import re
import subprocess
import sys
from pathlib import Path


def page_text(pdf, n):
    return subprocess.run(["pdftotext", "-layout", "-f", str(n), "-l", str(n), pdf, "-"],
                          capture_output=True, text=True).stdout


EN = re.compile(r"\b(the|of|and|is|find|if|in|to|then|value|which|are)\b", re.I)


def english_pages(texts):
    """Pages from the first "1." on that carry English question text: at
    least 8 common English words. Generous on purpose: a page with both
    scripts (some papers mix them) is kept, since a missing English page
    costs accuracy and an extra Hindi page only costs a little reading.
    Run after it: every question number 1..N must appear in draft.txt."""
    pages = sorted(texts)
    first = next((n for n in pages if re.search(r"^\s{0,8}1\.\s", texts[n], re.M)), pages[0])
    def english(t):
        # Plenty of English words, or an English page with little prose
        # (figures, or a part (b) continuing on the last page): no
        # Devanagari and a fair amount of Latin text. Hindi pages whose font
        # lost its Devanagari keep only ~30-40 Latin letters (formulas,
        # labels), so ask for 100.
        return len(EN.findall(t)) >= 8 or (not re.search(r"[\u0900-\u097F]", t)
                                           and len(re.findall(r"[A-Za-z]", t)) >= 100)
    keep = [n for n in pages if n >= first and english(texts[n])]
    # Mixed-script papers (an English page that also carries Devanagari, as
    # 2026 Mathematics 65/3) split questions across pages unpredictably:
    # render every page from the first question on.
    if any(len(re.findall(r"[\u0900-\u097F]", texts[n])) > 50 for n in keep):
        keep = [n for n in pages if n >= first]
    return keep


def headline_score(png):
    """Share of long horizontal ink runs on a page image. Devanagari joins
    each word under a continuous headline (shirorekha), so Hindi pages score
    about 0.004 and up; English pages score 0 to 0.001."""
    import numpy as np
    from PIL import Image
    a = np.array(Image.open(png).convert("L")) < 128
    runs = total = 0
    for row in a[::2]:
        d = np.diff(np.concatenate([[0], row.astype(int), [0]]))
        lengths = np.where(d == -1)[0] - np.where(d == 1)[0]
        runs += int((lengths >= 18).sum()); total += len(lengths)
    return runs / max(total, 1)


def scanned_english_pages(pdf, pages):
    """Scanned bilingual papers: skip only pages that are clearly Hindi
    (headline score >= 0.004 at 60 dpi); anything unclear is kept. The
    transcriber renders any page a missing question number points to."""
    import tempfile, glob
    tmp = tempfile.mkdtemp()
    subprocess.run(["pdftoppm", "-r", "60", "-gray", "-png", pdf, f"{tmp}/p"], stderr=subprocess.DEVNULL)
    keep = []
    for f in sorted(glob.glob(f"{tmp}/p-*.png")):
        n = int(re.search(r"-(\d+)\.png$", f).group(1))
        if n > 1 and headline_score(f) < 0.004:
            keep.append(n)
    return keep


def main(pdf, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    texts = {n: page_text(pdf, n) for n in range(1, pages + 1)}
    scanned = sum(len(re.sub(r"\s", "", t)) for t in texts.values()) < 100 * pages
    if scanned:
        keep = scanned_english_pages(pdf, pages)
    else:
        keep = english_pages(texts)
        (out / "draft.txt").write_text("".join(f"\n==== page {n} ====\n{texts[n]}" for n in keep))
    for n in keep:
        subprocess.run(["pdftoppm", "-r", "110", "-png", "-f", str(n), "-l", str(n), "-singlefile", pdf,
                        str(out / f"p-{n:02d}")], check=True, stderr=subprocess.DEVNULL)
    print(f"{pdf}: {'scanned' if scanned else 'text layer'}, {len(keep)} of {pages} pages rendered: {keep}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
