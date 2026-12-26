"""Everything that stands in front of the camera: the bottle, its cap and print, the cold drops, the oranges, the room and its light."""

import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import bottle as B

HERE = os.path.dirname(os.path.abspath(__file__))
R = math.radians
sc = bpy.context.scene
rnd = random.Random(3)
lin = lambda h: tuple(
    ((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    for c in (int(h[i : i + 2], 16) / 255 for i in (1, 3, 5))
) + (1,)


# ---------- materials ----------
def mat(name, **p):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in p.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return m, b, m.node_tree


def clear(m, T, b, tint=(0.96, 0.98, 0.95, 1)):
    """light passes through on its way to a shadow, so glass doesn't cast black ones"""
    out = next(n for n in T.nodes if n.type == "OUTPUT_MATERIAL")
    mix, tr, lp = (
        T.nodes.new("ShaderNodeMixShader"),
        T.nodes.new("ShaderNodeBsdfTransparent"),
        T.nodes.new("ShaderNodeLightPath"),
    )
    tr.inputs[0].default_value = tint
    T.links.new(lp.outputs["Is Shadow Ray"], mix.inputs[0])
    T.links.new(b.outputs[0], mix.inputs[1])
    T.links.new(tr.outputs[0], mix.inputs[2])
    T.links.new(mix.outputs[0], out.inputs[0])
    return m


def node(T, kind, **p):
    n = T.nodes.new(kind)
    for k, v in p.items():
        if k in n.inputs.keys():
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def bump(T, b, tex, strength, dist):
    n = node(T, "ShaderNodeBump", Strength=strength, Distance=dist)
    T.links.new(tex, n.inputs["Height"])
    T.links.new(n.outputs[0], b.inputs["Normal"])
    return n


def use(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    return o


def soft(o):
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return o


m, b, T = mat("glass", Base_Color=(0.975, 0.99, 0.97, 1), Roughness=0.0, IOR=1.5, Transmission_Weight=1.0)
GLASS = clear(m, T, b)
m, b, T = mat("water", Base_Color=(1, 1, 1, 1), Roughness=0.0, IOR=1.33, Transmission_Weight=1.0)
WATER = clear(m, T, b)


def juice_mat(name="juice", colour="#FFB534", scale=0.05):
    """cloudy orange juice: light goes in, wanders and comes out warmer; the skin is wet"""
    m, b, T = mat(
        name,
        Base_Color=lin(colour),
        Roughness=0.025,
        IOR=1.38,
        Subsurface_Weight=1.0,
        Subsurface_Scale=scale,
        Coat_Weight=0.35,
        Coat_Roughness=0.0,
    )
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.80, 0.36)
    b.inputs["Subsurface Anisotropy"].default_value = 0.0
    return m


JUICE = juice_mat()
CREAM, *_ = mat("print", Base_Color=lin("#FFF6E3"), Roughness=0.45)


def cap_mat():
    """lacquered metal"""
    m, b, T = mat(
        "cap", Base_Color=lin("#17713B"), Roughness=0.26, Metallic=0.0, Coat_Weight=0.8, Coat_Roughness=0.10
    )
    tc = node(T, "ShaderNodeTexCoord")
    n = node(T, "ShaderNodeTexNoise", Scale=90.0, Detail=3.0)
    T.links.new(tc.outputs["Object"], n.inputs["Vector"])
    bump(T, b, n.outputs["Fac"], 0.05, 0.004)
    return m


CAP = cap_mat()


# ---------- the bottle ----------
def cap():
    """a lacquered cap with fine ribs and the seven dots on top; returns the axis it turns on"""
    prof = [
        (0, 19.22),
        (1.72, 19.22),
        (1.92, 19.17),
        (2.05, 19.02),
        (2.10, 18.82),
        (2.10, 17.62),
        (2.14, 17.52),
        (2.14, 17.40),
        (2.08, 17.34),
        (1.98, 17.36),
        (1.95, 17.5),
        (1.95, 18.95),
        (0, 19.0),
    ]
    o = B.lathe("cap", prof, 720)
    # the ribs need their own rings to begin and end softly
    rows = [z for z in (17.75, 17.9, 18.05, 18.55, 18.68)]
    prof = prof[:5] + [(2.10, z) for z in reversed(rows)] + prof[5:]
    bpy.data.objects.remove(o)
    o = B.lathe("cap", prof, 720)
    for v in o.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r > 0.2085 and 1.785 < v.co.z < 1.86:
            a = math.atan2(v.co.y, v.co.x)
            k = 1 + 0.012 * (abs(math.cos(45 * a)) ** 0.7 - 1)
            v.co.x *= k
            v.co.y *= k
    use(o, CAP)
    parts = [o]
    for i in range(7):
        a = R(60 * i + 30)
        k = 0 if i == 6 else 0.086
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.036, depth=0.004, location=(k * math.cos(a), k * math.sin(a), 1.9225), vertices=48
        )
        parts.append(use(bpy.context.object, CREAM))
    e = bpy.data.objects.new("cap_axis", None)
    sc.collection.objects.link(e)
    e.location = (0, 0, 1.82)
    for p in parts:
        mw = p.matrix_world.copy()
        p.parent = e
        p.matrix_parent_inverse = Matrix.Translation((0, 0, -1.82))
        p.matrix_basis = mw
    return e, parts


def label():
    """printed straight onto the glass"""
    r, z0, z1, span = 0.3416, 0.235, 1.005, R(152)
    n = 96
    v, uv = [], []
    for i in range(n + 1):
        a = -math.pi / 2 - span / 2 + span * i / n
        v += [(r * math.cos(a), r * math.sin(a), z0), (r * math.cos(a), r * math.sin(a), z1)]
        uv += [(i / n, 0), (i / n, 1)]
    f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
    me = bpy.data.meshes.new("label")
    me.from_pydata(v, [], f)
    lay = me.uv_layers.new()
    for l in me.loops:
        lay.data[l.index].uv = uv[l.vertex_index]
    o = bpy.data.objects.new("label", me)
    sc.collection.objects.link(o)
    m, b, T = mat("ink", Base_Color=lin("#FFFDF6"), Roughness=0.5)
    t = node(T, "ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(HERE, "out", "label.png"))
    t.image.colorspace_settings.name = "Non-Color"
    T.links.new(t.outputs[0], b.inputs["Alpha"])
    return use(soft(o), m)


def drops(n, seed=3, keep=None):
    """cold water on the glass: small domes sitting on the outside, many tiny ones and a few big ones"""
    rnd = random.Random(seed)
    prof = [(r * 0.1, z * 0.1) for r, z in B.smooth(B.OUTER, 5) if 0.5 < z < 17.2]
    area = [0]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        area.append(area[-1] + (r0 + r1) / 2 * math.hypot(r1 - r0, z1 - z0))
    dome = bmesh.new()
    bmesh.ops.create_uvsphere(dome, u_segments=16, v_segments=12, radius=1)
    bmesh.ops.delete(dome, geom=[v for v in dome.verts if v.co.z < -0.02], context="VERTS")
    base = [v.co.copy() for v in dome.verts]
    idx = {v: i for i, v in enumerate(dome.verts)}
    faces = [[idx[v] for v in f.verts] for f in dome.faces]
    dome.free()
    V, F = [], []
    near = {}
    # big ones first, small ones fill the gaps
    todo = sorted((min(0.024, 0.0034 * math.exp(rnd.gauss(0.30, 0.74))) for _ in range(n)), reverse=True)
    for size in todo:
        for _ in range(4):
            s = rnd.random() * area[-1]
            i = next(i for i in range(len(prof) - 1) if area[i + 1] >= s)
            u = (s - area[i]) / (area[i + 1] - area[i])
            r = prof[i][0] + (prof[i + 1][0] - prof[i][0]) * u
            z = prof[i][1] + (prof[i + 1][1] - prof[i][1]) * u
            a = rnd.random() * 2 * math.pi
            cell = (round(a * r / 0.045), round(z / 0.045))
            if not any(
                math.hypot((a - q[0]) * r, z - q[1]) < (size + q[2]) * 1.03
                for dx in (-1, 0, 1)
                for dz in (-1, 0, 1)
                for q in near.get((cell[0] + dx, cell[1] + dz), ())
            ):
                break
        else:
            continue
        near.setdefault(cell, []).append((a, z, size))
        dr, dz = prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1]
        k = 1 / math.hypot(dr, dz)
        nr, nz = dz * k, -dr * k
        N = Vector((nr * math.cos(a), nr * math.sin(a), nz))
        X = Vector((-math.sin(a), math.cos(a), 0))
        Y = N.cross(X)
        P = Vector((r * math.cos(a), r * math.sin(a), z))
        big = max(0, size - 0.007)
        long = 1 + big * rnd.uniform(5, 40)
        flat = rnd.uniform(0.42, 0.6)
        w1, w2, p1, p2 = (
            rnd.uniform(0, 0.14),
            rnd.uniform(0, 0.10),
            rnd.uniform(0, 6.28),
            rnd.uniform(0, 6.28),
        )
        at = len(V)
        for c in base:
            t = math.atan2(c.y, c.x)
            q = 1 + w1 * math.cos(2 * t + p1) + w2 * math.cos(3 * t + p2)
            V.append(tuple(P + size * (X * c.x * q + Y * c.y * q * long + N * c.z * flat)))
        F += [[at + j for j in f] for f in faces]
    me = bpy.data.meshes.new("drops")
    me.from_pydata(V, [], F)
    o = bpy.data.objects.new("drops", me)
    sc.collection.objects.link(o)
    return use(soft(o), WATER)


# ---------- oranges and leaves ----------
def orange_skin():
    """pores of different sizes, a little unevenness, warmer and paler patches"""
    m, b, T = mat(
        "orange",
        Roughness=0.30,
        Subsurface_Weight=0.0,
        Subsurface_Scale=0.02,
        Coat_Weight=0.0,
        Coat_Roughness=0.30,
        Specular_IOR_Level=float(os.environ.get("SPEC", 0.14)),
    )
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.55, 0.08)
    tc = node(T, "ShaderNodeTexCoord")
    info = node(T, "ShaderNodeObjectInfo")
    n1 = node(T, "ShaderNodeTexNoise", Scale=2.2, Detail=3.0)
    wob = node(T, "ShaderNodeTexNoise", Scale=9.0, Detail=2.0)
    v1 = node(T, "ShaderNodeTexVoronoi", Scale=30.0, Randomness=1.0)
    v2 = node(T, "ShaderNodeTexVoronoi", Scale=52.0, Randomness=1.0)
    mp = node(T, "ShaderNodeMixRGB", blend_type="ADD")
    mp.inputs[0].default_value = 0.035
    T.links.new(tc.outputs["Object"], mp.inputs[1])
    T.links.new(wob.outputs["Color"], mp.inputs[2])
    T.links.new(tc.outputs["Object"], wob.inputs["Vector"])
    T.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    [T.links.new(mp.outputs[0], v.inputs["Vector"]) for v in (v1, v2)]
    r1, r2 = node(T, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"), node(
        T, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"
    )
    for r, v, top in ((r1, v1, 0.34), (r2, v2, 0.30)):
        r.inputs[1].default_value = 0.02
        r.inputs[2].default_value = top
        T.links.new(v.outputs["Distance"], r.inputs[0])
    dip = node(T, "ShaderNodeMath", operation="MULTIPLY_ADD")
    T.links.new(r2.outputs[0], dip.inputs[0])
    dip.inputs[1].default_value = 0.35
    T.links.new(r1.outputs[0], dip.inputs[2])
    add = node(T, "ShaderNodeMath", operation="MULTIPLY_ADD")
    T.links.new(wob.outputs["Fac"], add.inputs[0])
    add.inputs[1].default_value = 0.8
    T.links.new(dip.outputs[0], add.inputs[2])
    bump(T, b, add.outputs[0], 0.55, 0.011)
    c = node(T, "ShaderNodeValToRGB")
    c.color_ramp.elements[0].position, c.color_ramp.elements[1].position = 0.32, 0.72
    c.color_ramp.elements[0].color, c.color_ramp.elements[1].color = lin(
        os.environ.get("C1", "#F08600")
    ), lin(os.environ.get("C2", "#FFAE00"))
    T.links.new(n1.outputs["Fac"], c.inputs[0])
    dark = node(T, "ShaderNodeMixRGB", blend_type="MULTIPLY")
    T.links.new(c.outputs[0], dark.inputs[1])
    dark.inputs[2].default_value = (0.86, 0.72, 0.5, 1)
    inv = node(T, "ShaderNodeMath", operation="SUBTRACT")
    inv.inputs[0].default_value = 1.0
    T.links.new(r1.outputs[0], inv.inputs[1])
    T.links.new(inv.outputs[0], dark.inputs[0])
    T.links.new(dark.outputs[0], b.inputs["Base Color"])
    return m


SKIN = orange_skin()
STEM, *_ = mat("stem", Base_Color=lin("#7C8A4A"), Roughness=0.75)


def leaf_mat():
    m, b, T = mat(
        "leaf",
        Base_Color=lin("#2E7A2C"),
        Roughness=0.35,
        Coat_Weight=0.4,
        Coat_Roughness=0.18,
        Subsurface_Weight=0.35,
        Subsurface_Scale=0.02,
    )
    b.inputs["Subsurface Radius"].default_value = (0.4, 1.0, 0.15)
    tc = node(T, "ShaderNodeTexCoord")
    w = node(T, "ShaderNodeTexWave", Scale=9.0, Distortion=1.2, Detail=2.0)
    T.links.new(tc.outputs["Object"], w.inputs["Vector"])
    bump(T, b, w.outputs["Fac"], 0.12, 0.01)
    return m


LEAF = leaf_mat()


def leaf(length, width, bend=0.35, n=14):
    v, f = [], []
    for i in range(n + 1):
        u = i / n
        w = width * math.sin(math.pi * u**0.85) ** 0.9 * (1 - 0.15 * u)
        z = -bend * length * (u - 0.4) ** 2
        v += [(u * length, -w / 2, z + 0.10 * w), (u * length, 0, z), (u * length, w / 2, z + 0.10 * w)]
    for i in range(n):
        a = 3 * i
        f += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
    me = bpy.data.meshes.new("leaf")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("leaf", me)
    sc.collection.objects.link(o)
    s = o.modifiers.new("s", "SUBSURF")
    s.render_levels = 2
    return use(soft(o), LEAF)


def orange(x, y, r, turn=(0, 0, 0), leaves=0, z=None, seed=0):
    rnd = random.Random(seed + 77)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=160, ring_count=80)
    o = bpy.context.object
    o.name = "orange"
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    am = [rnd.uniform(0.006, 0.016) for _ in range(4)]
    for v in o.data.vertices:
        k = math.hypot(v.co.x, v.co.y)
        a = math.atan2(v.co.y, v.co.x)
        q = (
            1
            + am[0] * math.cos(2 * a + ph[0]) * k
            + am[1] * math.cos(3 * a + ph[1]) * k
            + am[2] * math.sin(3 * v.co.z + ph[2])
        )
        v.co *= q
        top = v.co.z > 0
        v.co.z *= 0.955 - (0.07 if top else 0.035) * math.exp(-((k / 0.17) ** 2))
        # the small folds around the stem
        if top and k < 0.5:
            v.co.z += 0.010 * math.exp(-(((k - 0.2) / 0.1) ** 2)) * math.cos(8 * a + ph[3])
    use(soft(o), SKIN)
    o.scale = (r, r, r)
    o.rotation_euler = turn
    o.location = (x, y, r * 0.955 if z is None else z)
    bpy.context.view_layer.update()
    pts = [
        (
            0.075 * (1 + 0.42 * math.cos(5 * t)) * math.cos(t),
            0.075 * (1 + 0.42 * math.cos(5 * t)) * math.sin(t),
        )
        for t in [2 * math.pi * i / 60 for i in range(60)]
    ]
    bm = bmesh.new()
    low = [bm.verts.new((px, py, 0.872)) for px, py in pts]
    high = [bm.verts.new((px * 0.75, py * 0.75, 0.905)) for px, py in pts]
    bm.faces.new(high)
    [bm.faces.new((low[i], low[(i + 1) % 60], high[(i + 1) % 60], high[i])) for i in range(60)]
    me = bpy.data.meshes.new("stem")
    bm.to_mesh(me)
    bm.free()
    s = bpy.data.objects.new("stem", me)
    sc.collection.objects.link(s)
    use(s, STEM)
    s.parent = o
    for i in range(leaves):
        l = leaf(0.95, 0.42)
        l.parent = o
        l.location = (0, 0, 0.90)
        l.rotation_euler = (R(rnd.uniform(-15, 15)), R(-24 - 14 * i), R(200 + 115 * i))
    return o


# ---------- the room and its light ----------
def sun(az, el, power, angle, colour="#FFFFFF"):
    L = bpy.data.lights.new("sun", "SUN")
    L.energy = power
    L.angle = R(angle)
    L.color = lin(colour)[:3]
    o = bpy.data.objects.new("sun", L)
    sc.collection.objects.link(o)
    d = Vector((math.cos(R(el)) * math.cos(R(az)), math.cos(R(el)) * math.sin(R(az)), math.sin(R(el))))
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return d


def box(at, to, w, h, power, colour="#FFFFFF", seen=True):
    L = bpy.data.lights.new("box", "AREA")
    L.shape = "RECTANGLE"
    L.size, L.size_y = w, h
    L.energy = power
    L.color = lin(colour)[:3]
    o = bpy.data.objects.new("box", L)
    sc.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    o.visible_glossy = o.visible_transmission = seen
    return o


def two_faced(m, T, b, throw, power):
    """what the camera (and anything seen through glass or in a reflection) sees is the wall's colour; the light it gives to other things is neutral"""
    out = next(n for n in T.nodes if n.type == "OUTPUT_MATERIAL")
    mix, em, lp = (
        T.nodes.new("ShaderNodeMixShader"),
        node(T, "ShaderNodeEmission", Color=lin(throw), Strength=power),
        T.nodes.new("ShaderNodeLightPath"),
    )
    T.links.new(lp.outputs["Is Diffuse Ray"], mix.inputs[0])
    T.links.new(b.outputs[0], mix.inputs[1])
    T.links.new(em.outputs[0], mix.inputs[2])
    T.links.new(mix.outputs[0], out.inputs[0])
    return m


def cyclorama(m, back=4.6, r=2.4):
    """floor and wall in one soft curve"""
    pts = (
        [(-9.0, 0.0), (back - r, 0.0)]
        + [
            (back - r + r * math.sin(a), r - r * math.cos(a))
            for a in [math.pi / 2 * i / 24 for i in range(1, 25)]
        ]
        + [(back, 14.0)]
    )
    v = [(x, y, z) for y, z in pts for x in (-16, 16)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)]
    me = bpy.data.meshes.new("room")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("room", me)
    sc.collection.objects.link(o)
    return use(soft(o), m)


def light(LOOK, wall="#5FB4EC", throw="#FFE9CC"):
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    if LOOK == "sun":  # morning sun on a cream wall, through leaves
        m, b, T = mat("plaster", Base_Color=lin("#F4EDE0"), Roughness=0.85)
        n = node(T, "ShaderNodeTexNoise", Scale=5.0, Detail=8.0)
        bump(T, b, n.outputs[0], 0.10, 0.05)
        cyclorama(m)
        bg.inputs[0].default_value = lin("#E4ECFA")
        bg.inputs[1].default_value = 0.45
        d = sun(-140, 33, 4.6, 0.55, "#FFEBD0")
        side = d.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(d)
        for i in range(150):
            l = leaf(rnd.uniform(0.6, 1.25), rnd.uniform(0.2, 0.4), 0.2, 6)
            a, h = rnd.uniform(-4.6, 4.8), rnd.uniform(-1.0, 4.6)
            far = rnd.uniform(6.0, 9.0)
            if math.hypot(a, h - 0.6) < 0.95 + 0.3 * rnd.random():
                bpy.data.objects.remove(l)
                continue
            l.location = Vector((0, 0, 1.2)) + d * far + side * a + up * h
            l.rotation_euler = (rnd.uniform(-1, 1), rnd.uniform(-1.2, 0.4), rnd.uniform(0, 6.28))
            l.visible_camera = l.visible_glossy = l.visible_transmission = False
        box((4.2, -3.0, 3.4), (0, 0, 1.0), 2.6, 4.6, 130)
        box((-3.4, 2.2, 2.6), (0, 0, 1.2), 0.7, 3.6, 60, "#FFF1DC")
    elif LOOK == "sky":  # high summer: a blue that makes the orange glow
        m, b, T = mat("sky", Base_Color=lin(wall), Roughness=0.8)
        two_faced(m, T, b, throw, 0.30)
        cyclorama(m, 5.4, 3.0)
        bg.inputs[0].default_value = lin("#F3EFE8")
        bg.inputs[1].default_value = 0.30
        sun(-52, 46, 4.4, 0.6, "#FFF3DE")
        box((-4.4, -1.6, 3.3), (0, 0, 1.8), 1.3, 5.4, 210)
        box((3.7, 2.3, 2.9), (0, 0, 2.2), 0.8, 4.6, 190, "#FFE8C8")
        box((-2.7, 3.2, 3.1), (0, 0, 2.4), 0.6, 4.0, 90, "#FFF1DA")
    else:  # night: the juice glows out of the dark
        m, b, T = mat("black", Base_Color=lin("#120E0B"), Roughness=0.25)
        cyclorama(m, 7.0)
        bg.inputs[1].default_value = 0.0
        box((-2.7, 1.9, 2.3), (0, 0, 1.3), 0.7, 4.2, 230, "#FFE0B0")
        box((2.7, 1.9, 2.3), (0, 0, 1.3), 0.7, 4.2, 230, "#FFE0B0")
        box((0, 3.0, 1.5), (0, 0, 1.4), 1.5, 2.6, 190, "#FFB45A", False)
        box((-1.8, -5.2, 2.6), (0, 0, 1.0), 2.4, 2.4, 170, "#FFF4E2")


def fruit():
    return [
        orange(x, y, r, turn, lv, seed=i)
        for i, (x, y, r, turn, lv) in enumerate(
            (
                (-0.92, 0.42, 0.385, (0.5, -0.35, 0.4), 0),
                (-1.62, 0.10, 0.40, (-0.2, 0.5, 1.2), 2),
                (0.98, 0.66, 0.39, (0.3, 0.45, 2.2), 0),
                (1.60, 0.12, 0.375, (-0.6, -0.2, 0.8), 0),
                (2.34, 0.75, 0.40, (0.9, 0.4, 0.2), 1),
                (-2.42, 0.85, 0.39, (0.4, 0.9, 0.5), 0),
                (0.42, 1.55, 0.40, (0.2, -0.7, 0.4), 0),
            )
        )
    ]
