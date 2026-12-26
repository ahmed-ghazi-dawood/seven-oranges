"""The juice that leaps out of the opened bottle: a real fluid simulation (Blender's Mantaflow).
   blender -b --factory-startup -P sim.py -- --cache C:/short/path --res 140 --frames 200

Slow motion is made in the physics: everything happens SLOW times slower, so gravity is SLOW^2 weaker and speeds are SLOW times smaller. One film frame = one step.
"""

import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bottle as B  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda n, d=None: argv[argv.index("--" + n) + 1] if "--" + n in argv else d
CACHE, RES, N, SLOW = opt("cache"), int(opt("res", 140)), int(opt("frames", 200)), float(opt("slow", 0.125))
POP = int(opt("pop", 12))
rnd = random.Random(int(opt("seed", 4)))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 60
sc.frame_start, sc.frame_end = 1, N
# metres a second -> units a second in slow motion
sc.use_gravity = True
sc.gravity = (0, 0, -98.1 * SLOW**2)
speed = lambda ms: ms * 10 * SLOW


def fluid(o, kind):
    m = o.modifiers.new("Fluid", "FLUID")
    m.fluid_type = kind
    return {
        "DOMAIN": lambda: m.domain_settings,
        "FLOW": lambda: m.flow_settings,
        "EFFECTOR": lambda: m.effector_settings,
    }[kind]()


def key(s, prop, pairs):
    for f, v in pairs:
        setattr(s, prop, v)
        s.keyframe_insert(prop, frame=f)
    act = s.id_data.animation_data.action
    for fc in act.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT" if prop == "use_inflow" else "LINEAR"


# ---------- the bottle is solid up to the neck, and there it is a cup
solid = B.lathe(
    "solid",
    [
        (0, 0.0),
        *B.smooth(B.OUTER, 4)[4:],
        (1.62, 18.80),
        (1.47, 18.70),
        (1.45, 18.4),
        (1.45, 15.5),
        (0, 15.5),
    ],
    96,
)
e = fluid(solid, "EFFECTOR")
e.effector_type = "COLLISION"
e.surface_distance = 0.0 if RES >= 220 else 0.35
bpy.ops.mesh.primitive_cylinder_add(radius=0.150, depth=0.23, location=(0, 0, 1.55 + 0.115), vertices=64)
rest = bpy.context.object
f = fluid(rest, "FLOW")
f.flow_type = "LIQUID"
f.flow_behavior = "GEOMETRY"
# ---------- what drives it: a push from below, and nine unequal fingers that lean outwards
bpy.ops.mesh.primitive_cylinder_add(radius=0.128, depth=0.07, location=(0, 0, 1.60), vertices=48)
base = bpy.context.object
f = fluid(base, "FLOW")
f.flow_type = "LIQUID"
f.flow_behavior = "INFLOW"
f.use_initial_velocity = True
key(f, "use_inflow", [(1, False), (POP, True), (POP + 96, False)])
for fr, ms in (
    (POP, 2.1),
    (POP + 16, 1.9),
    (POP + 28, 1.0),
    (POP + 38, 1.5),
    (POP + 50, 0.7),
    (POP + 72, 0.4),
    (POP + 96, 0.22),
):
    ms *= float(opt("push", 1.0))
    f.velocity_coord = (0.02 * speed(ms), -0.03 * speed(ms), speed(ms))
    f.keyframe_insert("velocity_coord", frame=fr)
FINGERS, (LEAN0, LEAN1), PUSH = (
    int(opt("fingers", 11)),
    (float(v) for v in opt("lean", "4,18").split(",")),
    float(opt("push", 1.0)),
)
for i in range(FINGERS):
    a = 2 * math.pi * (i + rnd.uniform(-0.28, 0.28)) / FINGERS
    lean = math.radians(rnd.uniform(LEAN0, LEAN1))
    ms = rnd.uniform(1.55, 2.35) * PUSH
    start = POP + rnd.randint(0, 7)
    size = rnd.uniform(0.032, 0.046)
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=size, location=(0.088 * math.cos(a), 0.088 * math.sin(a), 1.80), segments=20, ring_count=12
    )
    f = fluid(bpy.context.object, "FLOW")
    f.flow_type = "LIQUID"
    f.flow_behavior = "INFLOW"
    f.use_initial_velocity = True
    f.velocity_coord = (
        speed(ms) * math.sin(lean) * math.cos(a),
        speed(ms) * math.sin(lean) * math.sin(a),
        speed(ms) * math.cos(lean),
    )
    key(f, "use_inflow", [(1, False), (start, True), (start + rnd.randint(9, 24), False)])
bpy.ops.object.effector_add(type="TURBULENCE", location=(0, 0, 2.6))
t = bpy.context.object.field
t.strength = float(opt("wild", 0.4))
t.size = 0.55
t.noise = 1.0
t.seed = 11
t.flow = 0.0
# ---------- the room it happens in
x, z0, z1 = float(opt("wide", 1.25)), float(opt("low", 1.2)), float(opt("high", 4.2))
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (z0 + z1) / 2))
dom = bpy.context.object
dom.name = "domain"
dom.scale = (2 * x, 2 * x, z1 - z0)
bpy.ops.object.transform_apply(scale=True)
d = fluid(dom, "DOMAIN")
d.domain_type = "LIQUID"
d.resolution_max = RES
d.cache_directory = CACHE
d.cache_type = "ALL"
d.cache_frame_start, d.cache_frame_end = 1, N
for side in ("front", "back", "left", "right", "top", "bottom"):
    setattr(d, f"use_collision_border_{side}", False)
d.simulation_method = "FLIP"
d.flip_ratio = 0.96
d.particle_number = int(opt("seeds", 2))
d.particle_radius = 1.05
d.use_fractions = True
d.cfl_condition = 2.5
d.timesteps_min, d.timesteps_max = 1, 6
d.use_diffusion = True
d.viscosity_base, d.viscosity_exponent = 2.0, 6
d.surface_tension = float(opt("tension", 0.05))
d.use_mesh = True
d.mesh_scale = 2
d.mesh_generator = "IMPROVED"
d.mesh_particle_radius = 1.6
d.mesh_smoothen_pos = 1
d.mesh_smoothen_neg = 1
d.mesh_concave_upper = 3.5
d.mesh_concave_lower = 0.4
d.use_speed_vectors = True
os.makedirs(CACHE, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CACHE, "sim.blend"))
bpy.context.view_layer.objects.active = dom
dom.select_set(True)
print("BAKE", bpy.ops.fluid.bake_all())
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CACHE, "sim.blend"))
