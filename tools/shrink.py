"""Shrink a figure until it fits under QBF's recommended 1.5 MiB figure limit.

    python3 tools/shrink.py <file.png> [...]

Scales the image down in 10% steps (never below 1000 px on its long side
unless that is still too big) and re-saves it optimised, so labels stay
readable. tools/crop.py calls fit() on every crop.
"""
import io
import sys
from PIL import Image

CAP = 1536 * 1024 - 64 * 1024


def fit(im):
    """Return PNG bytes of im, scaled down only as far as the cap needs."""
    scale = 1.0
    while True:
        img = im if scale == 1.0 else im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=True)
        if buf.tell() <= CAP or max(img.size) < 600:
            return buf.getvalue(), img.size
        scale *= 0.9


if __name__ == "__main__":
    for path in sys.argv[1:]:
        data, size = fit(Image.open(path))
        open(path, "wb").write(data)
        print(f"{path}: {size[0]}x{size[1]}, {len(data) / 1048576:.2f} MiB")
