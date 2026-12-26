"""The bottle, its cap and its juice, turned on a lathe. 1 Blender unit = 10 cm."""

import math

import bpy

# outside of the glass: (radius, height) in cm, from the middle of the base to the lip; the inside follows
OUTER = [
    (0, 0.25),
    (2.2, 0.18),
    (2.9, 0.0),
    (3.22, 0.10),
    (3.38, 0.42),
    (3.40, 0.9),
    (3.40, 11.2),
    (3.36, 11.9),
    (3.20, 12.7),
    (2.86, 13.5),
    (2.42, 14.25),
    (2.06, 14.95),
    (1.86, 15.6),
    (1.79, 16.2),
    (1.79, 16.7),
    (2.02, 16.82),
    (2.06, 16.98),
    (2.02, 17.14),
    (1.84, 17.26),
    (1.84, 18.55),
    (1.80, 18.72),
    (1.70, 18.80),
]
INNER = [
    (1.56, 18.80),
    (1.47, 18.70),
    (1.45, 18.5),
    (1.45, 16.2),
    (1.52, 15.6),
    (1.74, 14.9),
    (2.10, 14.2),
    (2.55, 13.4),
    (2.88, 12.6),
    (3.06, 11.8),
    (3.12, 11.1),
    (3.12, 1.0),
    (3.02, 0.72),
    (2.7, 0.55),
    (1.6, 0.62),
    (0, 0.72),
]
LIP, NECK = 1.88, 0.145


def smooth(points, steps=6):
    """a soft curve through the points; long and short pieces can follow each other without loops"""
    n = len(points)
    d = [max(1e-6, math.dist(a, b)) for a, b in zip(points, points[1:])]
    slope = [[(b[k] - a[k]) / h for k in (0, 1)] for a, b, h in zip(points, points[1:], d)]
    m = (
        [slope[0]]
        + [
            [(slope[i - 1][k] * d[i] + slope[i][k] * d[i - 1]) / (d[i - 1] + d[i]) for k in (0, 1)]
            for i in range(1, n - 1)
        ]
        + [slope[-1]]
    )
    out = []
    for i in range(n - 1):
        h = min(d[i], 1.6)  # on a long straight piece the bend stays near its ends
        for s in range(steps):
            t = s / steps
            a, b = points[i], points[i + 1]
            out.append(
                tuple(
                    max(0.0, v) if k == 0 else v
                    for k, v in enumerate(
                        (2 * t**3 - 3 * t * t + 1) * a[k]
                        + (t**3 - 2 * t * t + t) * h * m[i][k]
                        + (3 * t * t - 2 * t**3) * b[k]
                        + (t**3 - t * t) * h * m[i + 1][k]
                        for k in (0, 1)
                    )
                )
            )
    return out + [points[-1]]


def lathe(name, profile, seg=128, k=0.1, closed=False):
    """turns a profile (radius, height) around the z axis"""
    v, f, rows = [], [], []
    for r, z in profile:
        if r * k < 1e-5:
            rows.append([len(v)])
            v.append((0, 0, z * k))
        else:
            rows.append(list(range(len(v), len(v) + seg)))
            v += [
                (r * k * math.cos(2 * math.pi * i / seg), r * k * math.sin(2 * math.pi * i / seg), z * k)
                for i in range(seg)
            ]
    for a, b in zip(rows, rows[1:] + ([rows[0]] if closed else [])):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                f.append((a[0], b[j], b[i]))
            elif len(b) == 1:
                f.append((a[i], a[j], b[0]))
            else:
                f.append((a[i], a[j], b[j], b[i]))
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.validate()
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    bm_fix(me)
    for p in me.polygons:
        p.use_smooth = True
    return o


def bm_fix(me):
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()


def glass(seg=192):
    return lathe("glass", smooth(OUTER, 5) + smooth(INNER, 5), seg)


def juice(top=15.6, seg=160):
    """the juice standing in the bottle up to a height; it reaches a hair into the glass, so there is no air between them"""
    inner = [(r + 0.012, z) for r, z in reversed(smooth(INNER, 5)) if z <= top]
    r = inner[-1][0]
    return lathe(
        "juice",
        [
            (0, inner[0][1] - 0.012),
            *inner[1:],
            (r, top),
            (r * 0.9, top - 0.05),
            (r * 0.5, top - 0.09),
            (0, top - 0.10),
        ],
        seg,
    )
