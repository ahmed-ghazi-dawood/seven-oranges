"""Every simulated frame as one small file: points, triangles, speeds (Blender units a frame).
blender -b --factory-startup -P pack.py -- --cache DIR --box x0,x1,y0,y1,z0,z1 --k 0.04 [--only 1-60] [--test]
"""

import os
import sys

import numpy as np
import pyopenvdb as vdb
from mathutils import kdtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fluid  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda n, d=None: argv[argv.index("--" + n) + 1] if "--" + n in argv else d
C = opt("cache")
wide, low, high = (float(opt(k, d)) for k, d in (("wide", 1.25), ("low", 1.2), ("high", 4.2)))
x0, x1, y0, y1, z0, z1 = map(float, opt("box", f"{-wide},{wide},{-wide},{wide},{low},{high}").split(","))
size = np.array([x1 - x0, y1 - y0, z1 - z0])
mid = np.array([x0 + x1, y0 + y1, z0 + z1]) / 2
big = size.max()
K = float(opt("k", 0))


def speeds(frame, v):
    """the grid's speed at every point (each component sits on its own cell face)"""
    g = vdb.read(os.path.join(C, "data", f"fluid_data_{frame:04d}.vdb"), "velocity")
    h = g.transform.voxelSize()[0]
    lo, hi = g.evalActiveVoxelBoundingBox()
    shape = [hi[i] - lo[i] + 3 for i in range(3)]
    a = np.zeros((*shape, 3), np.float32)
    g.copyToArray(a, ijk=tuple(c - 1 for c in lo))
    full = np.array([a.shape[0]])
    out = np.zeros_like(v)
    # in cells, from the corner of the room
    n = np.round(size / h)
    p = (v - (mid - size / 2)) / h
    for c in range(3):
        q = p - 0.5
        q[:, c] += 0.5
        q -= np.array(lo) - 1
        q = np.clip(q, 0, np.array(shape) - 1.001)
        i = q.astype(int)
        f = q - i
        s = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (
                        (f[:, 0] if dx else 1 - f[:, 0])
                        * (f[:, 1] if dy else 1 - f[:, 1])
                        * (f[:, 2] if dz else 1 - f[:, 2])
                    )
                    s = s + w * a[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, c]
        out[:, c] = s
    return out * h


def fit(a, b, vel):
    """how many frames' worth of movement one unit of grid speed is"""
    t = kdtree.KDTree(len(b))
    [t.insert(p, i) for i, p in enumerate(b)]
    t.balance()
    pick = np.random.default_rng(1).choice(len(a), min(1500, len(a)), False)
    best = None
    for k in np.linspace(0, 0.5, 26):
        d = np.median([t.find(p)[2] for p in a[pick] + k * vel[pick]])
        if best is None or d < best[0]:
            best = (d, k)
    return best


frames = sorted(int(f[11:15]) for f in os.listdir(os.path.join(C, "mesh")) if f.endswith(".gz"))
OUT = opt("to", "pack")
os.makedirs(os.path.join(C, OUT), exist_ok=True)
only = opt("only")
if only:
    a, b = map(int, only.split("-"))
    frames = [f for f in frames if a <= f <= b]


def shut(v, t, d, h):
    """surface tension the grid is too coarse for: holes narrower than twice d close again, everything else stays (grown by d, then shrunk by d)"""
    room = vdb.createLinearTransform(voxelSize=h)
    wide = d / h + 3

    def step(v, t, iso):
        p, tri, quad = vdb.FloatGrid.createLevelSetFromPolygons(
            v.astype(np.float32), triangles=t.astype(np.uint32), transform=room, halfWidth=wide
        ).convertToPolygons(isovalue=iso, adaptivity=0.0)
        quad = np.asarray(quad).reshape(-1, 4)
        t = np.concatenate([np.asarray(tri).reshape(-1, 3), quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]]).astype(
            np.int64
        )
        p = np.asarray(p, np.float32)
        a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
        return p, (t[:, ::-1] if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0 else t)

    v, t = step(v, t, d)
    v, t = step(v, t, -d)
    return v, t.astype(np.int32)


SHUT, FINE = float(opt("close", 0)), float(opt("voxel", 0.0065))


def one(f):
    v, t = fluid.clean(*fluid.raw(C, f), int(opt("least", 40)))
    if not len(v):
        return v, t
    v = fluid.soften(v, t, int(opt("soft", 2))) * big + mid
    if SHUT:
        v, t = shut(v, t, SHUT, FINE)
        v, t = fluid.clean(v, t, 60)
        v = fluid.soften(v, t, 1)
    return v, t


if "--test" in argv:
    for f in (30, 45, 60):
        v, t = one(f)
        w, _ = one(f + 1)
        s = speeds(f, v)
        print(
            "FIT frame",
            f,
            "distance %.4f at k = %.3f" % fit(v, w, s),
            "| standing still:",
            "%.4f" % fit(v, w, s * 0)[0],
            "| fastest %.3f units a frame at that k" % (np.linalg.norm(s, axis=1).max() * fit(v, w, s)[1]),
        )
else:
    for f in frames:
        if os.path.exists(os.path.join(C, OUT, f"{f:04d}.npz")) and "--skip" in argv:
            continue
        v, t = one(f)
        s = speeds(f, v) * K if len(v) else v
        np.savez(os.path.join(C, OUT, f"{f:04d}.npz"), v=v.astype(np.float32), t=t, s=s.astype(np.float32))
    print("PACKED", len(frames), "frames")
