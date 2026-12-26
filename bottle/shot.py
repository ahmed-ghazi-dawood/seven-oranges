"""One continuous shot: along the cold bottle, the cap turns and jumps off, the juice leaps out in slow motion.
blender -b --factory-startup -P shot.py -- --cache DIR --look sky --size 960x540 --samples 32 --step 2 [--stills 60,150] [--from 0 --to 300] --out out/x
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
bpy.ops.wm.read_factory_settings(use_empty=True)
import bottle as B  # noqa: E402
import room as Q  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda n, d=None: argv[argv.index("--" + n) + 1] if "--" + n in argv else d
LOOK, OUT, CACHE = opt("look", "sky"), os.path.abspath(opt("out", "out/shot")), opt("cache")
W, H = map(int, opt("size", "960x540").split("x"))
sc = bpy.context.scene
R = math.radians
END, TWIST, POP, FLOOD = (
    int(opt("end", 330)),
    int(opt("twist", 112)),
    int(opt("pop", 180)),
    int(opt("flood", 254)),
)
SIM = int(opt("simpop", 6))
SLOW = float(opt("slow", 0.125))
WAVE = opt("wave")
SHIFT = float(opt("shift", 0))
WAY = opt("way", "macro")
glide = lambda t: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(min(1, max(0, t)))


# ---------- the things ----------
glass = Q.use(B.glass(), Q.GLASS)
still = Q.use(B.juice(15.62), Q.JUICE)
full = Q.use(B.juice(17.55), Q.JUICE)
full.name = "full"
lid, lid_parts = Q.cap()
Q.label()
Q.drops(int(opt("drops", 9000)))
Q.light(LOOK)
if opt("fruit", "1") == "1":
    Q.fruit()
flow = bpy.data.objects.new("flow", bpy.data.meshes.new("flow"))
sc.collection.objects.link(flow)


# time itself: the pop is quick, the crown opens in super slow motion, then everything speeds up into the
# flood (film frame, simulated frames per film frame)
RAMP = [
    (POP, 1.45),
    (POP + 12, 1.30),
    (POP + 32, 0.36),
    (POP + 78, 0.30),
    (POP + 116, 0.80),
    (POP + 200, 1.0),
]


def rate(f):
    for (a, u), (b, v) in zip(RAMP, RAMP[1:]):
        if f <= b:
            t = max(0, (f - a) / (b - a))
            return u + (v - u) * t * t * (3 - 2 * t)
    return RAMP[-1][1]


CLOCK = [0.0]
for g in range(POP, END + 3):
    CLOCK.append(CLOCK[-1] + rate(g + 0.5))
# simulated frames since the pop
since = lambda f: 0.0 if f <= POP else CLOCK[int(f - POP)] + (f - POP - int(f - POP)) * rate(f)


def mesh(o, file, frac, speed, m, place=None):
    """one simulated frame as a mesh, moved on by a part of a frame along its own speeds; the speeds also make the motion blur"""
    d = np.load(file)
    v, t, s = d["v"] + d["s"] * frac, d["t"], d["s"] * speed * sc.render.fps
    if place is not None:
        v, s = place(v), place(s, False)
    old = o.data
    me = bpy.data.meshes.new(o.name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(len(t) * 3)
    me.loops.foreach_set("vertex_index", t.ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set("loop_start", np.arange(0, len(t) * 3, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(t), bool))
    me.update(calc_edges=True)
    me.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set(
        "vector", s.astype(np.float32).ravel()
    )
    me.materials.append(m)
    o.data = me
    bpy.data.meshes.remove(old)


def pour(f):
    """the simulated juice of this frame"""
    n = SIM + since(f)
    k = int(n)
    p = os.path.join(CACHE or "", opt("pack", "pack"), f"{k:04d}.npz")
    on = f >= POP and os.path.exists(p)
    flow.hide_render = not on
    still.hide_render = f < POP
    full.hide_render = f >= POP
    if on:
        mesh(flow, p, n - k, rate(f), Q.JUICE)


wave = bpy.data.objects.new("wave", bpy.data.meshes.new("wave"))
sc.collection.objects.link(wave)
wave.visible_shadow = False


def flood(f):
    """the tank in front of the lens; it travels with the camera"""
    p = os.path.join(WAVE or "", "pack", f"{f - FLOOD + 1:04d}.npz")
    on = f >= FLOOD and os.path.exists(p)
    wave.hide_render = not on
    if not on:
        return
    near = 0.40 * C.lens / 18
    M = np.array(cam.matrix_world)

    def place(v, point=True):
        q = np.stack(
            [v[:, 0], v[:, 2] - (0.012 if point else 0), -(v[:, 1] + (0.07 + near if point else 0))], 1
        )
        q[:, 0] -= C.shift_x * 36 / C.lens * q[:, 2]
        return q @ M[:3, :3].T + (M[:3, 3] if point else 0)

    mesh(wave, p, 0.0, 1.0, Q.JUICE, place)


# ---------- fine drops that tear off the crown: every one flies its own way in the same slow time, some of
# them past the lens ----------
SPRAY = []
g_ = 98.1 * SLOW**2


def spray(n):
    rnd = np.random.default_rng(11)
    base = bpy.data.meshes.new("drop")
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    bm.to_mesh(base)
    bm.free()
    base.polygons.foreach_set("use_smooth", [True] * len(base.polygons))
    base.materials.append(Q.JUICE)
    for i in range(n):
        near = i < n * 0.10
        a = rnd.uniform(0, 2 * math.pi)
        lean = abs(rnd.normal(0, 0.34)) + 0.08
        up = rnd.triangular(1.5, 3.2, 4.5) * 10 * SLOW
        v = Vector((math.cos(a) * lean * up - 0.10 * up, math.sin(a) * lean * up, up))
        size = min(0.026, 0.0055 * math.exp(rnd.normal(0, 0.55)))
        if near:
            v = Vector(
                (rnd.uniform(-0.14, 0.42) * up, -rnd.uniform(0.50, 0.95) * up, rnd.uniform(0.55, 0.95) * up)
            )
            size = rnd.uniform(0.006, 0.013)
        o = bpy.data.objects.new("drop", base)
        sc.collection.objects.link(o)
        p = Vector((rnd.uniform(-0.10, 0.10), rnd.uniform(-0.10, 0.10), rnd.uniform(1.95, 2.02)))
        SPRAY.append(
            (
                o,
                p,
                v,
                size,
                rnd.uniform(0.0, 0.16) if not near else rnd.uniform(0.0, 0.05),
                rnd.uniform(1.10, 1.75),
                rnd.uniform(0, 6.28),
                rnd.uniform(7, 15),
            )
        )


def spray_at(f):
    s = since(f) / 60
    for o, p, v, size, t0, long, ph, w in SPRAY:
        t = s - t0
        o.hide_render = t <= 0 or f < POP
        if o.hide_render:
            o.scale = (0, 0, 0)
            continue
        drag = 1 / (1 + 0.35 * t)
        o.location = p + v * t * drag - Vector((0, 0, g_ * t * t / 2))
        d = v * drag - Vector((0, 0, g_ * t))
        k = 1 + (long - 1) * math.exp(-t * 1.6) * (0.75 + 0.25 * math.cos(w * t + ph))
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        o.scale = (size / math.sqrt(k), size / math.sqrt(k), size * k)


spray(int(opt("spray", 420)))


def cap_at(f):
    """a turn on its thread, a crack, then up and tumbling away in the same slow motion as the juice"""
    # seconds of the simulation
    t = (f - TWIST) / (POP - TWIST)
    turn = -R(430) * glide(t * 0.86) if t > 0 else 0
    up = 0.10 * glide(t * 0.92) if t > 0 else 0
    s = since(f) / 60
    v, g = 3.35 * 10 * SLOW, 98.1 * SLOW**2
    lid.location = (0.26 * s, 0.16 * s, 1.82 + up + v * s - g * s * s / 2)
    lid.rotation_euler = Euler((R(74) * s * 1.25, R(-38) * s * 1.1, turn - R(150) * s), "XYZ")


# the camera: one move through these points (film frame: looks at, stands at, focus, lens, stop)
PATH = [
    (0, (-0.02, 0, 0.84), (-0.95, -1.95, 0.96), (0.0, -0.335, 0.88), 85, 4.0),
    (TWIST, (0.0, 0, 1.66), (0.10, -2.60, 1.90), (0.0, -0.19, 1.74), 85, 4.5),
    (POP, (0.0, 0, 1.97), (0.50, -3.35, 1.95), (0.0, -0.12, 1.95), 66, 5.0),
    (POP + 40, (-0.06, 0, 2.56), (1.00, -4.55, 1.70), (0.0, -0.25, 2.55), 46, 5.6),
    (END, (-0.10, 0, 2.74), (2.05, -4.05, 1.78), (0.0, -0.35, 2.75), 46, 5.6),
]
if WAY == "macro":
    PATH[2:] = [
        (POP, (0.0, 0, 1.99), (0.46, -3.10, 1.98), (0.0, -0.12, 1.95), 70, 5.0),
        (POP + 38, (-0.05, 0, 2.66), (0.94, -4.20, 1.78), (0.0, -0.25, 2.55), 50, 5.6),
        (END, (-0.09, 0, 2.92), (1.95, -3.75, 1.86), (0.0, -0.35, 2.80), 48, 5.6),
    ]
if WAY == "hero":
    PATH = [
        (0, (0.02, 0, 1.02), (0.0, -5.60, 1.12), (0.0, -0.33, 0.9), 56, 6.0),
        (int(TWIST * 0.40), (0.02, 0, 1.13), (0.03, -5.05, 1.24), (0.0, -0.33, 1.1), 58, 6.0),
        (TWIST + 14, (0.0, 0, 1.70), (0.18, -3.20, 1.92), (0.0, -0.20, 1.74), 74, 5.0),
        (POP, (0.0, 0, 1.97), (0.46, -3.10, 1.96), (0.0, -0.12, 1.95), 70, 5.0),
        (POP + 38, (-0.05, 0, 2.66), (0.94, -4.20, 1.78), (0.0, -0.25, 2.55), 50, 5.6),
        (END, (-0.09, 0, 2.92), (1.95, -3.75, 1.86), (0.0, -0.35, 2.80), 48, 5.6),
    ]
# the big still for the website has more sky above the cap
if WAY == "hero" and W > 3000:
    PATH[0] = (0, (0.02, 0, 1.17), (0.0, -5.60, 1.22), (0.0, -0.33, 0.9), 49, 6.0)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
C = cam.data
C.dof.use_dof = True


def curve(f):
    """a smooth path through the points (cubic, continuous speed)"""
    x = [p[0] for p in PATH]
    P = [np.array([*p[1], *p[2], *p[3], p[4], p[5]], float) for p in PATH]
    i = max(0, min(len(x) - 2, next((k - 1 for k in range(1, len(x)) if f <= x[k]), len(x) - 2)))
    m = (
        [np.zeros(11)]
        + [
            (
                (P[k + 1] - P[k]) / (x[k + 1] - x[k]) * (x[k] - x[k - 1])
                + (P[k] - P[k - 1]) / (x[k] - x[k - 1]) * (x[k + 1] - x[k])
            )
            / (x[k + 1] - x[k - 1])
            for k in range(1, len(x) - 1)
        ]
        + [(P[-1] - P[-2]) / (x[-1] - x[-2]) * 0.6]
    )
    m[0] = (P[1] - P[0]) / (x[1] - x[0]) * (0.8 if WAY == "macro" else 0.0)
    h = x[i + 1] - x[i]
    t = (f - x[i]) / h
    return (
        (2 * t**3 - 3 * t * t + 1) * P[i]
        + (t**3 - 2 * t * t + t) * h * m[i]
        + (3 * t * t - 2 * t**3) * P[i + 1]
        + (t**3 - t * t) * h * m[i + 1]
    )


def camera(f):
    C.shift_x = SHIFT
    c = curve(f)
    at, eye, sharp = Vector(c[0:3]), Vector(c[3:6]), Vector(c[6:9])
    cam.location = eye
    q = (at - eye).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler("XYZ")
    C.lens = c[9]
    far = (sharp - eye).dot((q @ Vector((0, 0, -1))))
    u = glide((f - FLOOD - 6) / 26)
    C.dof.focus_distance = 1 / ((1 - u) / far + u / (0.42 * c[9] / 18))
    C.dof.aperture_fstop = c[10] / 10


# ---------- go ----------
def setup(samples):
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    c = sc.cycles
    c.device = "GPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    c.denoiser = "OPTIX"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces = 14
    c.transmission_bounces = 12
    c.glossy_bounces = 6
    c.diffuse_bounces = 4
    c.transparent_max_bounces = 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 8
    r = sc.render
    r.resolution_x, r.resolution_y = W, H
    r.fps = 60
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    r.use_motion_blur = opt("blur", "1") == "1"
    r.motion_blur_shutter = 0.5 * int(opt("step", 1))
    v = sc.view_settings
    v.view_transform = "Khronos PBR Neutral"
    v.exposure = float(opt("light", 0.0))


def frame(f):
    for g in (f - 1, f, f + 1):
        camera(g)
        cap_at(g)
        spray_at(g)
        C.keyframe_insert("shift_x", frame=g)
        [
            (o.keyframe_insert("location", frame=g), o.keyframe_insert("scale", frame=g))
            for o, *_ in SPRAY
            if f >= POP
        ]
        [
            o.keyframe_insert(k, frame=g)
            for o, ks in ((cam, ("location", "rotation_euler")), (lid, ("location", "rotation_euler")))
            for k in ks
        ]
        C.keyframe_insert("lens", frame=g)
    camera(f)
    spray_at(f)
    sc.frame_set(f)
    bpy.context.view_layer.update()
    pour(f)
    flood(f)


setup(int(opt("samples", 32)))
os.makedirs(OUT, exist_ok=True)
name = lambda f: os.path.join(OUT, f"f_{f:04d}.png")
todo = (
    [int(v) for v in opt("stills").split(",")]
    if opt("stills")
    else list(range(int(opt("from", 0)), int(opt("to", END)) + 1, int(opt("step", 1))))
)
part, parts = map(int, opt("part", "0/1").split("/"))
todo = todo if opt("stills") else todo[part::parts]
for f in todo:
    if not opt("stills") and os.path.exists(name(f)):
        continue
    frame(f)
    sc.render.filepath = name(f)
    bpy.ops.render.render(write_still=True)
    print("made", f, flush=True)
