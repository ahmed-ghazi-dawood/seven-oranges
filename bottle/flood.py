"""Juice that floods the lens: a flat tank right in front of the camera fills up, waves and all. 1 unit = 10 cm; x to the right, z up, the camera looks along +y.
blender -b --factory-startup -P flood.py -- --cache DIR --res 180 --frames 84"""

import math
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda n, d=None: argv[argv.index("--" + n) + 1] if "--" + n in argv else d
CACHE, RES, N, SLOW = opt("cache"), int(opt("res", 180)), int(opt("frames", 84)), float(opt("slow", 0.125))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 60
sc.frame_start, sc.frame_end = 1, N
sc.gravity = (0, 0, -98.1 * SLOW**2)
X, Y0, Y1, Z0, Z1 = 0.50, -0.07, 0.09, -0.34, 0.42


def fluid(o, kind):
    m = o.modifiers.new("Fluid", "FLUID")
    m.fluid_type = kind
    return {"DOMAIN": lambda: m.domain_settings, "FLOW": lambda: m.flow_settings}[kind]()


def jet(at, size, turn, speeds, on):
    """liquid out of a box: speeds [(frame, units a second on screen)], direction = up, turned by `turn` degrees to the right"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    o = bpy.context.object
    o.scale = size
    o.rotation_euler = (0, math.radians(turn), 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    f = fluid(o, "FLOW")
    f.flow_type = "LIQUID"
    f.flow_behavior = "INFLOW"
    f.use_initial_velocity = True
    a = math.radians(turn)
    for fr, v in speeds:
        f.velocity_coord = (v * math.sin(a), 0.02 * v, v * math.cos(a))
        f.keyframe_insert("velocity_coord", frame=fr)
    for fr, v in ((1, False), on[0:1] + (True,), on[1:2] + (False,)):
        f.use_inflow = v
        f.keyframe_insert("use_inflow", frame=fr)
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT" if "use_inflow" in fc.data_path else "LINEAR"


deep = Y1 - Y0
mid = (Y0 + Y1) / 2
# the first wave, from the lower left
jet(
    (-0.40, mid - 0.01, -0.29),
    (0.13, deep * 0.72, 0.05),
    28,
    [(3, 1.45), (20, 1.3), (40, 0.9), (80, 0.5)],
    (3, 66),
)
# its answer from the right
jet(
    (0.43, mid + 0.015, -0.30),
    (0.09, deep * 0.66, 0.045),
    -20,
    [(10, 1.2), (30, 1.1), (50, 0.8), (80, 0.4)],
    (10, 66),
)
# and the rest comes up from below
jet(
    (0.02, mid, -0.312),
    (0.86, deep * 0.92, 0.035),
    5,
    [(12, 0.35), (26, 1.05), (44, 1.75), (62, 1.7), (84, 1.0)],
    (12, N + 1),
)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, mid, (Z0 + Z1) / 2))
dom = bpy.context.object
dom.name = "domain"
dom.scale = (2 * X, deep, Z1 - Z0)
bpy.ops.object.transform_apply(scale=True)
d = fluid(dom, "DOMAIN")
d.domain_type = "LIQUID"
d.resolution_max = RES
d.cache_directory = CACHE
d.cache_type = "ALL"
d.cache_frame_start, d.cache_frame_end = 1, N
d.use_collision_border_top = False
d.simulation_method = "FLIP"
d.flip_ratio = 0.95
d.particle_number = 2
d.particle_radius = 1.05
d.use_fractions = False
d.cfl_condition = 2.5
d.timesteps_min, d.timesteps_max = 1, 6
d.use_diffusion = True
d.viscosity_base, d.viscosity_exponent = 2.0, 6
d.surface_tension = float(opt("tension", 0.15))
d.use_mesh = True
d.mesh_scale = 2
d.mesh_generator = "IMPROVED"
d.mesh_particle_radius = 1.6
d.mesh_smoothen_pos = d.mesh_smoothen_neg = 1
d.mesh_concave_upper, d.mesh_concave_lower = 3.5, 0.4
d.use_speed_vectors = True
os.makedirs(CACHE, exist_ok=True)
bpy.context.view_layer.objects.active = dom
dom.select_set(True)
print("BAKE", bpy.ops.fluid.bake_all())
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CACHE, "sim.blend"))
