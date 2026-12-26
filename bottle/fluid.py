"""Raw fluid out of the simulation's cache: a clean mesh with the speed of every point, for true motion blur."""

import glob
import gzip
import os
import struct

import numpy as np


def raw(cache, frame):
    """points (in Blender units) and triangles of one simulated frame"""
    f = os.path.join(cache, "mesh", f"fluid_mesh_{frame:04d}.bobj.gz")
    if not os.path.exists(f):
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32)
    b = gzip.open(f).read()
    n = struct.unpack_from("<i", b)[0]
    v = np.frombuffer(b, np.float32, n * 3, 4).reshape(-1, 3)
    at = 4 + 12 * n
    at += 4 + 12 * struct.unpack_from("<i", b, at)[0]
    t = struct.unpack_from("<i", b, at)[0]
    return v.copy(), np.frombuffer(b, np.int32, t * 3, at + 4).reshape(-1, 3).copy()


def pieces(n, tri):
    """which separate piece every point belongs to"""
    a, b = tri.ravel(), tri[:, [1, 2, 0]].ravel()
    a, b = np.concatenate([a, b]), np.concatenate([b, a])
    o = np.argsort(a, kind="stable")
    a, b = a[o], b[o]
    start = np.flatnonzero(np.r_[True, a[1:] != a[:-1]])
    who = a[start]
    root = np.arange(n)
    while True:
        # whole pieces join at once
        least = np.minimum.reduceat(root[b], start)
        mine = root[who]
        o = np.lexsort((least, mine))
        first = np.flatnonzero(np.r_[True, mine[o][1:] != mine[o][:-1]])
        low = root.copy()
        top = mine[o][first]
        low[top] = np.minimum(low[top], least[o][first])
        while True:
            jump = low[low]
            if (jump == low).all():
                break
            low = jump
        if (low == root).all():
            return root
        root = low


def soften(v, tri, turns=2, k=0.5):
    """takes the grid's little steps out of the surface without letting it shrink (Taubin)"""
    a = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2], tri[:, 1], tri[:, 2], tri[:, 0]])
    b = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0], tri[:, 0], tri[:, 1], tri[:, 2]])
    n = np.maximum(1, np.bincount(a, minlength=len(v)))[:, None]
    for i in range(turns * 2):
        s = np.stack([np.bincount(a, v[b, c], len(v)) for c in range(3)], 1) / n
        v = v + (k if i % 2 == 0 else -k * 1.02) * (s - v)
    return v.astype(np.float32)


def clean(v, tri, least=40):
    """drops the crumbs that would only flicker"""
    if not len(v):
        return v, tri
    r = pieces(len(v), tri)
    size = np.bincount(r, minlength=len(v))[r]
    keep = size >= least
    new = np.cumsum(keep) - 1
    return v[keep], new[tri[keep[tri].all(1)]].astype(np.int32)
