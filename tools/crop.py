import sys, glob
from PIL import Image
import numpy as np
src, out, x0, y0, x1, y1 = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7])
k, pad = 300 / 110, 12
rgb = Image.open(glob.glob(src)[0]).convert("RGB")
box = (int(x0 * k) - pad, int(y0 * k) - pad, int(x1 * k) + pad, int(y1 * k) + pad)
c = rgb.crop(box)
a = np.array(c.convert("L")); ys, xs = np.where(a < 200)
c = c.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, c.width), min(ys.max() + pad, c.height)))
# Keep colour only where the figure has it (photos, coloured graphs);
# black-and-white diagrams stay grayscale, which keeps them small.
sat = np.array(c.convert("HSV"))[:, :, 1]
if (sat > 60).mean() < 0.01:
    c = c.convert("L")
sys.path.insert(0, __import__('os').path.dirname(__file__))
from shrink import fit
data, size = fit(c)
open(out, 'wb').write(data); print(out, size)
