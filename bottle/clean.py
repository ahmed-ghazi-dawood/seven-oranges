"""The sun stands so that its mirror image on the bottle's shoulder breaks into two hard white chips for the first
two seconds. They are taken off the finished pictures: the juice around each one closes over the place.

   python clean.py out/open        the untouched pictures are kept in out/open/before"""

import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageFilter

# where the two are: picture, and the place in it if it were 2560 x 1440
FIRST = [(30, 1628, -150), (36, 1638, 50), (44, 1616, 236), (52, 1590, 415), (60, 1567, 597), (68, 1545, 778)]
FIRST += [(76, 1520, 947), (84, 1497, 1100), (92, 1484, 1229), (100, 1466, 1348), (108, 1452, 1440), (116, 1440, 1520)]
SECOND = [(48, 1500, -130), (56, 1506, 92), (64, 1495, 317), (72, 1484, 518), (80, 1467, 761), (88, 1457, 954)]
SECOND += [(96, 1446, 1120), (104, 1437, 1269), (112, 1428, 1380), (120, 1415, 1410), (132, 1400, 1520)]


def close(a, hole):
    """every point in the hole becomes the mean of its neighbours, so colour and shading run on from the edge"""
    a = np.pad(a, ((1, 1), (1, 1), (0, 0)), "edge")
    hole = np.pad(hole, 1)
    a[hole] = a[~hole].mean(0)
    for _ in range(4000):
        a[1:-1, 1:-1][hole[1:-1, 1:-1]] = (
            (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:])[hole[1:-1, 1:-1]] / 4
        )
        # the picture's own edge has no neighbour outside: it repeats itself
        a[0], a[-1], a[:, 0], a[:, -1] = a[1], a[-2], a[:, 1], a[:, -2]
    return a[1:-1, 1:-1]


def one(job):
    folder, i = job
    name = os.path.join(folder, f"f_{i:04d}.png")
    kept = os.path.join(folder, "before", f"f_{i:04d}.png")
    picture = Image.open(kept if os.path.exists(kept) else name)
    a = np.asarray(picture.convert("RGB")).astype(np.float64)
    h, w = a.shape[:2]
    k = h / 1440
    white = np.zeros((h, w), bool)
    for path, tall in ((FIRST, 95), (SECOND, 120)):
        n, x, y = np.array(path, float).T
        if n[0] <= i <= n[-1]:
            x, y = np.interp(i, n, x) * k, np.interp(i, n, y) * k
            part = np.s_[max(0, int(y - tall * k)) : max(0, int(y + tall * k)), int(x - 75 * k) : int(x + 75 * k)]
            # the juice around it has hardly any blue
            white[part] |= a[part][..., 2] > 140
    if white.sum() < 12 * k * k:
        return False
    r = round(17 * k)
    hole = np.asarray(Image.fromarray(white).convert("L").filter(ImageFilter.MaxFilter(2 * r + 1))) > 0
    y, x = np.nonzero(hole)
    part = np.s_[max(0, y.min() - 6) : y.max() + 7, max(0, x.min() - 6) : x.max() + 7]
    a[part] = close(a[part], hole[part])
    if not os.path.exists(kept):
        os.makedirs(os.path.dirname(kept), exist_ok=True)
        shutil.copy2(name, kept)
    Image.fromarray((a + 0.5).clip(0, 255).astype(np.uint8)).save(name)
    return True


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)
    jobs = [(folder, i) for i in range(28, 134) if os.path.exists(os.path.join(folder, f"f_{i:04d}.png"))]
    with ProcessPoolExecutor() as pool:
        print(sum(pool.map(one, jobs)), "pictures cleaned")
