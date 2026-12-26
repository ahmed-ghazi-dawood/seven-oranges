"""Pictures for the brand's website, from the same room and light as the film:
blender -b --factory-startup -P stills.py -- --what box6|box12|box24|days|roll --size 1000x1150 --samples 96 --out out/site/box6.png
"""

import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
bpy.ops.wm.read_factory_settings(use_empty=True)
import bottle as B  # noqa: E402
import room as Q  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda n, d=None: argv[argv.index("--" + n) + 1] if "--" + n in argv else d
WHAT, OUT = opt("what"), os.path.abspath(opt("out"))
W, H = map(int, opt("size").split("x"))
sc = bpy.context.scene
R = math.radians


def bottles(level, places, drops=5000, seed=3, name="b"):
    """one bottle, set up as often as needed"""
    before = set(sc.collection.all_objects)
    Q.use(B.glass(), Q.GLASS)
    Q.use(B.juice(level), Q.JUICE)
    lid, _ = Q.cap()
    Q.label()
    Q.drops(drops, seed)
    made = [o for o in sc.collection.all_objects if o not in before]
    c = bpy.data.collections.new(name)
    for o in made:
        [k.objects.unlink(o) for k in list(o.users_collection)]
        c.objects.link(o)
    for i, (x, y, z, turn) in enumerate(places):
        e = bpy.data.objects.new(name + str(i), None)
        e.instance_type = "COLLECTION"
        e.instance_collection = c
        e.location = (x, y, z)
        e.rotation_euler = (0, 0, turn)
        sc.collection.objects.link(e)


def carton(w, d, h, file):
    """an open box of thick paper with print on its long side"""
    m, b, T = Q.mat("paper", Base_Color=Q.lin("#FFF1D6"), Roughness=0.72)
    n = Q.node(T, "ShaderNodeTexNoise", Scale=60.0, Detail=4.0)
    Q.bump(T, b, n.outputs[0], 0.08, 0.004)
    t = 0.022
    for x, y, sx, sy in ((0, -d / 2, w, t), (0, d / 2, w, t), (-w / 2, 0, t, d), (w / 2, 0, t, d)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h / 2))
        o = bpy.context.object
        o.scale = (sx + t, sy + (t if sx < sy else 0), h)
        bpy.ops.object.transform_apply(scale=True)
        v = o.modifiers.new("b", "BEVEL")
        v.width = 0.003
        v.segments = 2
        Q.use(o, m)
    p, b, T = Q.mat("print_", Roughness=0.62)
    i = Q.node(T, "ShaderNodeTexImage")
    i.image = bpy.data.images.load(os.path.join(HERE, file))
    T.links.new(i.outputs[0], b.inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(
        size=1, location=(0, -d / 2 - t / 2 - 0.0015, h / 2), rotation=(R(90), 0, 0)
    )
    o = bpy.context.object
    o.scale = (w - 0.03, h - 0.03, 1)
    Q.use(o, p)


def look(eye, at, lens, stop=8.0, sharp=None):
    c = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", c)
    sc.collection.objects.link(o)
    sc.camera = o
    o.location = eye
    o.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    c.lens = lens
    c.dof.use_dof = True
    c.dof.focus_distance = (Vector(sharp or at) - Vector(eye)).length
    c.dof.aperture_fstop = stop / 10
    return o


def setup(samples, clear=False):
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
    c.adaptive_threshold = 0.015
    c.use_denoising = True
    c.denoiser = "OPTIX"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces = 14
    c.transmission_bounces = 12
    c.transparent_max_bounces = 14
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 8
    r = sc.render
    r.resolution_x, r.resolution_y = W, H
    r.fps = 60
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA" if clear else "RGB"
    r.film_transparent = clear
    sc.view_settings.view_transform = "Khronos PBR Neutral"


setup(int(opt("samples", 96)), WHAT in ("roll", "one"))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
if WHAT.startswith("box"):
    n = int(WHAT[3:])
    cols, rows = {6: (3, 2), 12: (4, 3), 24: (6, 4)}[n]
    s = 0.745
    w, d = cols * s + 0.09, rows * s + 0.09
    Q.light("sky")
    carton(w, d, 1.02, f"out/box{n}.png")
    import random

    rnd = random.Random(n)
    bottles(
        15.62,
        [
            ((i - (cols - 1) / 2) * s, (j - (rows - 1) / 2) * s, 0.02, R(rnd.uniform(-16, 16)))
            for i in range(cols)
            for j in range(rows)
        ],
        2600,
    )
    k = {6: 1.0, 12: 1.22, 24: 1.70}[n]
    look((1.9 * k, -7.2 * k, 3.7 * k), ({24: -0.10}.get(n, 0.0), 0, 0.86), 78, 14, (0, -d / 2, 1.0))
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
elif WHAT == "days":
    Q.light("sky", "#17773F", "#FFEFD8")
    [
        bottles(v, [(x, 0, 0, R(t))], 5200, 3 + i, "d%d" % i)
        for i, (v, x, t) in enumerate(((15.62, -1.45, -7), (8.7, 0.0, 4), (2.3, 1.45, 9)))
    ]
    look((0.0, -8.6, 1.62), (0.0, 0, 1.13), 54, 11, (0, -0.33, 1.0))
    sc.camera.data.shift_x = float(opt("shift", 0))
    sc.camera.data.shift_y = 0.033
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
elif WHAT == "one":  # one orange that rolls to the right, one full turn, for the film's ending
    Q.light("sky")
    bpy.data.objects["room"].hide_render = True
    o = Q.orange(0, 0, 1.0, (0, 0, 0), 0, z=0.0, seed=23)
    from mathutils import Matrix

    turn = Euler((1.1, 0.5, 0.0)).to_matrix()
    c = bpy.data.cameras.new("cam")
    k = bpy.data.objects.new("cam", c)
    sc.collection.objects.link(k)
    sc.camera = k
    c.type = "ORTHO"
    c.ortho_scale = 2.10
    k.location = (0, -12, 1.6)
    k.rotation_euler = (Vector((0, 0, 0)) - Vector(k.location)).to_track_quat("-Z", "Y").to_euler()
    n = int(opt("count", 60))
    part, parts = map(int, opt("part", "0/1").split("/"))
    sc.render.use_motion_blur = False
    for i in ([int(v) for v in opt("stills").split(",")] if opt("stills") else range(n))[part::parts]:
        file = os.path.join(OUT, f"r_{i:04d}.png")
        if os.path.exists(file):
            continue
        o.rotation_euler = (Matrix.Rotation(2 * math.pi * i / n, 3, "Y") @ turn).to_euler()
        sc.render.filepath = file
        bpy.ops.render.render(write_still=True)
        print("made", i, flush=True)
elif WHAT == "roll":  # seven oranges roll in from the right and stop in a line
    import random

    rnd = random.Random(5)
    Q.light("sky")
    room = bpy.data.objects["room"]
    room.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=60)
    f = bpy.context.object
    f.is_shadow_catcher = True
    r0 = 0.46
    step = 1.16
    balls = []
    for i in range(7):
        r = r0 * rnd.uniform(0.95, 1.04)
        o = Q.orange(0, 0, r, (0, 0, 0), 0, seed=20 + i)
        balls.append(
            (
                o,
                r,
                (i - 3) * step + rnd.uniform(-0.03, 0.03),
                rnd.uniform(-0.05, 0.05),
                Euler((rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))).to_matrix(),
                0.13 * i,
            )
        )
    look((0.0, -13.0, 1.75), (0.0, 0, 0.50), 50, 16, (0, -0.4, 0.4))
    END = int(opt("end", 170))

    def place(f):
        for o, r, x, y, turn, wait in balls:
            # rolls out, a little too far, and back
            t = max(0.0, f / 60 - wait)
            far = 10.4
            u = min(1.0, t / 1.75)
            go = 1 - (1 - u) ** 3
            back = 0.055 * math.sin(min(1, max(0, (t - 1.45) / 0.75)) * math.pi) * -1
            px = x + far * (1 - go) + back
            o.location = (px, y, r * 0.965)
            from mathutils import Matrix

            o.rotation_euler = (Matrix.Rotation((px - x) / r, 3, "Y") @ turn).to_euler()

    todo = (
        [int(v) for v in opt("stills").split(",")]
        if opt("stills")
        else list(range(0, END, int(opt("step", 1))))
    )
    part, parts = map(int, opt("part", "0/1").split("/"))
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    for f in todo if opt("stills") else todo[part::parts]:
        file = os.path.join(OUT, f"f_{f:04d}.png")
        if os.path.exists(file) and not opt("stills"):
            continue
        for g in (f - 1, f, f + 1):
            place(g)
            [
                (o.keyframe_insert("location", frame=g), o.keyframe_insert("rotation_euler", frame=g))
                for o, *_ in balls
            ]
        sc.frame_set(f)
        sc.render.filepath = file
        bpy.ops.render.render(write_still=True)
        print("made", f, flush=True)
