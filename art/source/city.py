"""Calle Real corner, modelled in Blender and rendered at pixel size (one sample position per pixel, no smoothing).
blender -b -P art/source/city.py -- <frame|all> [frames]"""

import bpy, math, random, sys, json, os
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r")
os.makedirs(OUT, exist_ok=True)
RX, RY, SPAN, N = 1280, 1240, 27.5, 60
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else ["6"]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
rnd = random.Random(4)
MATS = {}
ANIM = []


def mat(hexc, rough=0.9, metal=0.0, emit=0.0):
    key = (hexc, rough, metal, emit)
    if key not in MATS:
        m = bpy.data.materials.new(hexc)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        c = [(int(hexc[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)] + [1]
        b.inputs["Base Color"].default_value = c
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if emit:
            b.inputs["Emission Color"].default_value = c
            b.inputs["Emission Strength"].default_value = emit
        MATS[key] = m
    return MATS[key]


def reg(ob, m, parent=None):
    if ob.name not in S.collection.objects:
        S.collection.objects.link(ob)
    if m:
        ob.data.materials.append(m if not isinstance(m, str) else mat(m))
    ob.color = (rnd.random(), rnd.random(), rnd.random(), 1)
    if parent:
        ob.parent = parent
    return ob


def mesh(name, vs, fs, m, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.update()
    return reg(bpy.data.objects.new(name, me), m, parent)


def box(x, y, z, w, d, h, m, parent=None, rot=0):
    """min corner x,y,z"""
    o = mesh(
        "b",
        [(a * w, b * d, c * h) for c in (0, 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))],
        [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
        m,
        parent,
    )
    o.location = (x, y, z)
    o.rotation_euler.z = rot
    return o


def boxes(lst, m, parent=None):
    vs, fs = [], []
    for x, y, z, w, d, h in lst:
        k = len(vs)
        vs += [(x + a * w, y + b * d, z + c * h) for c in (0, 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
        fs += [tuple(i + k for i in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return mesh("bs", vs, fs, m, parent)


def cyl(x, y, z, r0, r1, h, m, n=10, parent=None):
    vs = [
        (r * math.cos(math.tau * (i + 0.5) / n), r * math.sin(math.tau * (i + 0.5) / n), q) for r, q in ((r0, 0), (r1, h)) for i in range(n)
    ]
    fs = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh("c", vs, fs, m, parent)
    o.location = (x, y, z)
    return o


ICO = {}


def ball(x, y, z, r, m, sub=2, sq=(1, 1, 1), parent=None, jit=0):
    if sub not in ICO:
        import bmesh

        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        me = bpy.data.meshes.new("ico")
        bm.to_mesh(me)
        bm.free()
        ICO[sub] = me
    me = ICO[sub].copy()
    me.transform(Matrix.Scale(r, 4))
    o = bpy.data.objects.new("s", me)
    o.location = (x, y, z)
    o.scale = sq
    if jit:
        for v in o.data.vertices:
            v.co *= 1 + rnd.uniform(-jit, jit)
    return reg(o, m, parent)


def wall(ox, oy, ang, z, L, H, holes, m, th=0.22, parent=None):
    """Wall starting at ox,oy running along ang, with real openings. holes: (u, v, w, h, arched)"""
    c = bpy.data.curves.new("w", "CURVE")
    c.dimensions = "2D"
    c.fill_mode = "BOTH"
    c.extrude = th / 2

    def spl(pts):
        s = c.splines.new("POLY")
        s.points.add(len(pts) - 1)
        for p, q in zip(s.points, pts):
            p.co = (q[0], q[1], 0, 1)
        s.use_cyclic_u = True

    spl([(0, 0), (L, 0), (L, H), (0, H)])
    for u, v, w, h, ar in holes:
        if ar:
            r = w / 2
            spl(
                [(u, v), (u + w, v)]
                + [(u + r + r * math.cos(math.pi * i / 10), v + h - r + r * math.sin(math.pi * i / 10)) for i in range(11)]
            )
        else:
            spl([(u, v), (u + w, v), (u + w, v + h), (u, v + h)])
    o = bpy.data.objects.new("w", c)
    reg(o, m, parent)
    o.matrix_world = Matrix.Translation((ox, oy, z)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    return o


def along(ox, oy, ang, u, d):
    return ox + u * math.cos(ang) + d * math.sin(ang), oy + u * math.sin(ang) - d * math.cos(ang)  # d>0 = outwards for ang=0


def strip(ox, oy, ang, u, d0, z, L, dep, h, m):
    """box along a wall; d0 outward start"""
    x, y = along(ox, oy, ang, u, d0)
    return box(x, y, z, L, dep, h, m, rot=ang)


WHITE, TRIM, BLUE, DBLUE, GLASS = "e4e9e6", "f4f6f2", "3b7fa6", "2b5f84", "4b6b7c"
C = 1.7  # chamfer


SIGNS = {}


SCALE = {}  # how many pixels each dot of a sign's lettering takes


def ident(ob, *rgb):
    """Give an object a known colour (0-255) in the ID pass."""
    ob.color = [((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in rgb] + [1]
    return ob


def sign(key, ob, col, at, down=False, scale=2):
    ident(ob, *(round(c * 255) for c in col))
    SIGNS[key] = (ob, Vector(at), [round(c * 255) for c in col], down)
    SCALE[key] = scale


def villanueva():
    bay, n = 1.55, 5
    L = bay * n
    sides = [(C, 0, 0, L), (0, C + L, -math.pi / 2, L)]  # right wing, left wing (outward normal faces the street)
    ch = C * math.sqrt(2)
    allw = [(ox, oy, a, l, n, bay) for ox, oy, a, l in sides] + [(0, C, -math.pi / 4, ch, 1, ch)]
    for ox, oy, a, l, k, b in allw:
        corner = k == 1
        hw = b * 0.72 if not corner else b * 0.6
        g = [(i * b + (b - hw) / 2, 0.001, hw, 1.75 if not corner else 2.0, True) for i in range(k)]
        wall(ox, oy, a, 0, l, 2.25, g, BLUE)
        wall(ox, oy, a, 2.4, l, 1.75, [(i * b + (b - hw) / 2, 0.02, hw, 1.5, True) for i in range(k)], WHITE)
        t = [(i * b + (b - hw) / 2, 0.02, hw, 1.2, False) for i in range(k)]
        wall(ox, oy, a, 4.28, l, 1.4 if not corner else 1.95, t if not corner else [(b * 0.2, 0.02, b * 0.6, 1.65, True)], WHITE)
        for z, dep, h, m in ((2.25, 0.3, 0.15, TRIM), (4.15, 0.26, 0.13, TRIM), (5.68, 0.42, 0.14, TRIM)):
            if corner and z > 5:
                continue
            strip(ox, oy, a, -0.02, dep, z, l + 0.04, dep + 0.2, h, m)
        if not corner:
            strip(ox, oy, a, 0, 0.12, 5.82, l, 0.2, 0.34, WHITE)
            strip(ox, oy, a, 0, 0.16, 6.14, l, 0.28, 0.07, TRIM)
        else:  # rounded crown over the corner
            wall(ox, oy, a, 6.23, l, 0.02, [], TRIM, 0.5)
            r = l / 2
            pts = [(r + r * math.cos(math.pi * i / 14), 0.62 * math.sin(math.pi * i / 14)) for i in range(15)]
            c = bpy.data.curves.new("cr", "CURVE")
            c.dimensions = "2D"
            c.fill_mode = "BOTH"
            c.extrude = 0.2
            s = c.splines.new("POLY")
            s.points.add(14)
            s.use_cyclic_u = True
            for p, q in zip(s.points, pts):
                p.co = (q[0], q[1], 0, 1)
            o = reg(bpy.data.objects.new("cr", c), WHITE)
            o.matrix_world = Matrix.Translation((ox, oy, 6.23)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
        # balustrades, pilasters, recessed wall with doors
        for z in (2.42, 4.3):
            strip(ox, oy, a, 0, 0.0, z + 0.36, l, 0.07, 0.06, TRIM)
            for i in range(int(l / 0.2)):
                strip(ox, oy, a, i * 0.2 + 0.07, -0.01, z, 0.07, 0.05, 0.36, TRIM)
        for i in range(k + 1):
            for z, h, w in ((0, 2.25, 0.3), (2.4, 1.75, 0.2), (4.28, 1.4, 0.2)):
                strip(ox, oy, a, min(max(i * b - w / 2, 0), l - w), 0.17, z, w, 0.1, h, DBLUE if z == 0 else TRIM)
        inset = 1.0
        for z, h, m in ((0, 2.25, "35607a"), (2.4, 1.75, "b9c8cc"), (4.28, 1.4, "b9c8cc")):
            strip(ox, oy, a, -0.4 if not corner else 0, -inset, z, l + 0.4, 0.1, h, m)
            for i in range(k):
                strip(ox, oy, a, i * b + b * 0.3, -inset + 0.05, z + (0.02 if z else 0.02), b * 0.4, 0.1, h * 0.68, GLASS)
                strip(ox, oy, a, i * b + b * 0.49, -inset + 0.09, z, 0.05, 0.1, h * 0.68, TRIM)
        for z in (2.3, 4.2):
            strip(ox, oy, a, 0, -0.1, z, l, 1.0, 0.08, "8fa3ab")
    # roof: hipped tin roofs behind the parapets
    e = C + L
    mesh(
        "roof",
        [
            (C, 0.3, 5.95),
            (e, 0.3, 5.95),
            (e, 4.4, 5.95),
            (4.4, 4.4, 5.95),
            (4.4, e, 5.95),
            (0.3, e, 5.95),
            (0.3, C, 5.95),
            (2.3, 2.3, 6.75),
            (e, 2.3, 6.75),
            (2.3, e, 6.75),
        ],
        [(0, 1, 8, 7), (1, 2, 8), (8, 2, 3, 7), (7, 3, 4, 9), (4, 5, 9), (5, 6, 7, 9), (6, 0, 7)],
        "6f9aa6",
    )
    for i in range(20):
        box(C + 0.3 + i * 0.55, 0.3, 5.97, 0.05, 0.05, 0.01, "5d8794")
    for i in range(24):
        q = C + 0.4 + i * 0.44
        mesh("rib", [(q, 0.3, 5.98), (q + 0.05, 0.3, 5.98), (q + 0.05, 2.3, 6.78), (q, 2.3, 6.78)], [(0, 1, 2, 3)], "5d8794")
        mesh("rib", [(0.3, q, 5.98), (0.3, q + 0.05, 5.98), (2.3, q + 0.05, 6.78), (2.3, q, 6.78)], [(3, 2, 1, 0)], "5d8794")
    box(4.4, 4.4, 0, L, L, 0.1, "7f8b90")
    F = {
        "Z": "11111 00001 00010 00100 01000 10000 11111",
        "N": "10001 11001 10101 10101 10011 10001 10001",
        "E": "11111 10000 10000 11110 10000 10000 11111",
        "B": "11110 10001 10001 11110 10001 10001 11110",
    }
    ce, x = 0.235, 3.05
    vs, fs = [], []  # name painted on the tin roof
    for ch in "ZNEB":
        for j, row in enumerate(F[ch].split()):
            for i, b in enumerate(row):
                if b == "1":
                    k = len(vs)
                    y0, y1 = 0.42 + (6 - j) * ce, 0.42 + (7 - j) * ce
                    vs += [
                        (x + i * ce, y0, 6.03 + (y0 - 0.3) * 0.4),
                        (x + (i + 1) * ce, y0, 6.03 + (y0 - 0.3) * 0.4),
                        (x + (i + 1) * ce, y1, 6.03 + (y1 - 0.3) * 0.4),
                        (x + i * ce, y1, 6.03 + (y1 - 0.3) * 0.4),
                    ]
                    fs.append((k, k + 1, k + 2, k + 3))
        x += 6.2 * ce
    mesh("name", vs, fs, "fbfbf4")
    q0 = C + 1.55 * 2 + 0.15
    sign("CAFE NAHUM", box(q0 - 0.6, -0.42, 2.3, 4.15, 0.08, 0.66, "24473f"), (1, 0, 0), (q0 - 0.44, -0.42, 2.83), scale=3)
    # cafe: striped awning, chalkboard, tables outside the third bay of the right wing
    x0 = C + bay * 2
    for i in range(10):
        q = x0 + i * bay * 2 / 10
        mesh(
            "aw",
            [
                (q, -0.12, 2.2),
                (q + bay / 5, -0.12, 2.2),
                (q + bay / 5, -1.1, 1.75),
                (q, -1.1, 1.75),
                (q, -1.1, 1.6),
                (q + bay / 5, -1.1, 1.6),
            ],
            [(0, 1, 2, 3), (3, 2, 5, 4)],
            "3f8f86" if i % 2 else "eef2ee",
        )
    for tx in (x0 + 0.5, x0 + 2.0):
        cyl(tx, -1.55, 0.12, 0.3, 0.3, 0.05, "eef2ee", 12).location.z = 0.55
        cyl(tx, -1.55, 0.12, 0.04, 0.04, 0.45, "3a4a54")
        for dx in (-0.5, 0.5):
            cyl(tx + dx, -1.55, 0.12, 0.13, 0.13, 0.3, "3f8f86", 8)
        cyl(tx, -1.5, 0.6, 0.05, 0.06, 0.14, "8fb98a", 8)


def lathe(profile, m, parent=None, n=14, sq=(1, 1)):
    """A smooth turned shape from (radius, height) steps."""
    vs, fs = [], []
    for r, z in profile:
        vs += [(r * sq[0] * math.cos(math.tau * i / n), r * sq[1] * math.sin(math.tau * i / n), z) for i in range(n)]
    for k in range(len(profile) - 1):
        fs += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    fs += [tuple(range(n))[::-1], tuple(range(len(vs) - n, len(vs)))]
    return soft(mesh("l", vs, fs, m, parent))


def soft(o):
    for face in o.data.polygons:
        face.use_smooth = True
    return o


def joint(x, y, z, parent):
    e = bpy.data.objects.new("j", None)
    S.collection.objects.link(e)
    e.location = (x, y, z)
    e.parent = parent
    return e


RIG = {}
SKINS = ("d9a17c", "b98260", "dca583", "94614a")
HAIRS = ("2a232e", "4a363f", "2c3b4a", "6e4e54")


def person(x, y, z, top, leg="394b5c", hair=None, rot=0, s=1.0, sit=False, parent=None, umb=None, skin=None, look=None):
    """A rounded figure facing +y, with hips, knees, shoulders and elbows that the poses below can move."""
    n = len(RIG)
    skin, hair = skin or SKINS[n * 7 % 4], hair or HAIRS[n * 5 % 4]
    look = n % 4 if look is None else look
    e = bpy.data.objects.new("p", None)
    S.collection.objects.link(e)
    e.location, e.rotation_euler.z, e.scale = (x, y, z), rot, (s, s, s)
    if parent:
        e.parent = parent
    hip = joint(0, 0, 0.42, e)
    j = {"hip": hip, "sit": sit}
    lathe([(0.1, -0.06), (0.165, 0), (0.175, 0.1), (0.165, 0.24), (0.13, 0.37), (0.06, 0.43)], top, hip, sq=(1, 0.8))
    if look == 1:  # a skirt
        lathe([(0.2, -0.16), (0.17, 0.02), (0.15, 0.08)], leg, hip, sq=(1, 0.85))
    for k, side in (("l", -1), ("r", 1)):
        thigh = joint(side * 0.08, 0, 0, hip)
        lathe([(0.06, -0.22), (0.08, -0.1), (0.085, 0.02)], leg, thigh, 10)
        knee = joint(0, 0, -0.2, thigh)
        lathe([(0.05, -0.18), (0.062, 0.02)], leg if look != 1 else skin, knee, 10)
        soft(ball(0, 0.035, -0.185, 0.072, "1f2a36" if n % 3 else "fbfbf4", 2, (0.9, 1.35, 0.6), knee))
        arm = joint(side * 0.175, 0, 0.34, hip)
        lathe([(0.048, -0.17), (0.062, -0.04), (0.05, 0.03)], top, arm, 10)
        elbow = joint(0, 0, -0.16, arm)
        lathe([(0.04, -0.14), (0.046, 0.015)], top if n % 2 else skin, elbow, 10)
        soft(ball(0, 0, -0.16, 0.052, skin, 2, parent=elbow))
        j.update({"thigh_" + k: thigh, "knee_" + k: knee, "arm_" + k: arm, "elbow_" + k: elbow})
    head = joint(0, 0, 0.42, hip)
    j["head"] = head
    soft(ball(0, 0.01, 0.17, 0.185, skin, 3, (1, 0.95, 1), head))
    soft(ball(0, -0.045, 0.22, 0.2, hair, 3, (1.02, 0.95, 0.88), head))
    soft(ball(0.05, 0.1, 0.32, 0.1, hair, 2, (1.5, 0.8, 0.6), head))
    boxes([(-0.08, 0.17, 0.15, 0.032, 0.03, 0.055), (0.048, 0.17, 0.15, 0.032, 0.03, 0.055)], "1f2a36", head)
    if look == 1:  # long hair
        soft(ball(0, -0.12, 0.08, 0.15, hair, 2, (1.1, 0.6, 1.4), head))
    elif look == 2:  # a bun
        soft(ball(0, -0.13, 0.38, 0.09, hair, 2, parent=head))
    elif look == 3:  # a cap
        cap = ("c9665f", "fbfbf4", "2f769f")[n % 3]
        soft(ball(0, -0.02, 0.27, 0.198, cap, 3, (1.03, 1, 0.62), head))
        soft(ball(0, 0.17, 0.25, 0.1, cap, 2, (1.2, 1.2, 0.2), head))
    if umb:
        cyl(0.2, 0.12, 0.6, 0.015, 0.015, 0.95, "3a4a54", 5, e)
        cyl(0.2, 0.12, 1.45, 0.55, 0.03, 0.25, umb, 12, e)
    RIG[e.name] = j
    if sit:
        hip.location.z = 0.36
    if umb:
        bend(e, arm_r=0.9, elbow_r=1.2)
    elif sit:
        bend(e, thigh_l=1.5, thigh_r=1.5, knee_l=-1.45, knee_r=-1.45, arm_l=0.7, arm_r=0.7, elbow_l=0.6, elbow_r=0.6)
    return e


def bend(p, **angles):
    """Swing joints forwards (positive) or backwards; arm_l_out style names swing sideways."""
    j = RIG[p.name]
    for name, a in angles.items():
        if name.endswith("_out"):
            j[name[:-4]].rotation_euler.y = -a if name[-5] == "r" else a
        else:
            j[name].rotation_euler.x = a


def stride(p, phase, power=1.0):
    """One pose of a walk (power 1) or a run (power 1.6). A full turn of phase is two steps."""
    a, b = math.sin(phase), math.cos(phase)
    bend(
        p,
        thigh_l=0.55 * power * a,
        thigh_r=-0.55 * power * a,
        knee_l=-0.15 - 0.75 * power * max(0, b),
        knee_r=-0.15 - 0.75 * power * max(0, -b),
        arm_l=-0.5 * power * a,
        arm_r=0.5 * power * a,
        elbow_l=0.35 * power,
        elbow_r=0.35 * power,
    )
    RIG[p.name]["hip"].location.z = 0.41 + 0.03 * power * abs(b)
    RIG[p.name]["hip"].rotation_euler.x = -0.12 * (power - 0.7)


def along_path(points, u):
    """Position and heading at u (0 to 1) of the way along straight runs with rounded corners."""
    spans = [math.dist(a, b) for a, b in zip(points, points[1:])]
    d = (u % 1) * sum(spans)
    for a, b, l in zip(points, points[1:], spans):
        if d <= l:
            k = d / l
            return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, math.atan2(-(b[0] - a[0]), b[1] - a[1])
        d -= l
    return (*points[-1], 0)


def curve(points, r=0.6, steps=6):
    """Round the corners of a route."""
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        ka, kc = min(0.5, r / math.dist(a, b)), min(0.5, r / math.dist(b, c))
        p, q = [b[i] + (a[i] - b[i]) * ka for i in (0, 1)], [b[i] + (c[i] - b[i]) * kc for i in (0, 1)]
        for k in range(steps + 1):
            t = k / steps
            out.append(tuple((1 - t) ** 2 * p[i] + 2 * t * (1 - t) * b[i] + t * t * q[i] for i in (0, 1)))
    return out + [points[-1]]


def stroll(p, points, start=0.0, loop=True, power=1.0, z=None):
    """Walk a route once per animation. A closed route repeats; an open one begins and ends out of sight."""
    route = curve(points + points[:2]) if loop else curve(points)
    if loop:
        cut = min(range(len(route)), key=lambda i: math.dist(route[i], route[-1]) if i < len(route) // 2 else 99)
        route = route[cut:] if math.dist(route[cut], route[-1]) < 0.01 else [route[-1]] + route[1:]
    size = sum(math.dist(a, b) for a, b in zip(route, route[1:]))
    steps = max(1, round(size / (0.62 * p.scale.x * power)))
    z = p.location.z if z is None else z

    def go(t):
        u = (t / N + start) % 1
        x, y, a = along_path(route, u)
        p.location, p.rotation_euler.z = (x, y, z), a
        stride(p, math.tau * steps * u, power)

    ANIM.append(go)


def swing(t, times=1, late=0.0):
    return math.sin(math.tau * (t / N * times + late))


def chat(p, late=0.0):
    """Talk with the hands, nod, shift weight."""

    def go(t):
        talk = max(0, swing(t, 1, late))
        bend(p, arm_r=0.25 + 0.75 * talk, elbow_r=0.5 + 0.9 * talk + 0.35 * talk * swing(t, 5, late), arm_l=0.15, elbow_l=0.3)
        RIG[p.name]["head"].rotation_euler = (0.1 * swing(t, 3, late), 0, 0.3 * swing(t, 1, late + 0.2))
        RIG[p.name]["hip"].rotation_euler.y = 0.05 * swing(t, 1, late)

    ANIM.append(go)


def hail(p, late=0.0, side="r"):
    """Wave at someone, with a little hop of the shoulders."""

    def go(t):
        bend(p, **{f"arm_{side}": 2.7, f"arm_{side}_out": 0.35 + 0.35 * swing(t, 6, late), f"elbow_{side}": 0.25})
        RIG[p.name]["hip"].location.z = 0.42 + 0.02 * abs(swing(t, 3, late))
        RIG[p.name]["head"].rotation_euler.z = 0.15 * swing(t, 1, late)

    ANIM.append(go)


def racket(p):
    hand = joint(0, 0, -0.17, RIG[p.name]["elbow_r"])
    cyl(0, 0, -0.34, 0.016, 0.016, 0.34, "1f2a36", 5, hand)
    o = cyl(0, 0, -0.48, 0.15, 0.15, 0.025, "fbfbf4", 14, hand)
    o.rotation_euler.x = math.pi / 2


def smash(p, near, t, z, late=0.0):
    """Shuffle on the spot, then jump and swing as the shuttle arrives (near goes to 1)."""
    hit = max(0, (near - 0.7) / 0.3)
    stride(p, math.tau * (t / N * 8 + late), 0.5)
    bend(p, arm_r=0.6 + 2.3 * hit, elbow_r=0.9 - 0.6 * hit, arm_l=0.5 + 0.9 * hit, arm_l_out=0.3 + 0.5 * hit)
    p.location.z = z + 0.2 * math.sin(math.pi / 2 * hit)


def parade(make, points, count, spin=1.0, pause=0.0, at=0.0, z=0.0, pose=None):
    """Identical travellers on one open route, each taking the next one's place, so the loop never shows."""
    route = curve(points, 1.6)
    things = [make() for _ in range(count)]

    def go(t):
        k = min(1, t / N / (1 - pause))
        k = k * k * (3 - 2 * k) if pause else k
        for i, o in enumerate(things):
            u = (at + (i + k) / count) % 1
            x, y, a = along_path(route, u)
            o.location, o.rotation_euler.z = (x, y, z), a
            if pose:
                pose(o, t, u, i)

    ANIM.append(go)
    return things


def shopper(points, z=0.12, **looks):
    """Steps out of one doorway and into another."""
    p = person(*points[0], z, **looks)
    stroll(p, points, loop=False, z=z)
    size = p.scale.x

    def door(t):
        u = t / N
        k = min(1, u * 14, (1 - u) * 14)
        p.scale = (size * k,) * 3

    ANIM.append(door)


def fish(x, y, late):
    f = joint(0, 0, 0, None)
    soft(ball(0, 0, 0, 0.2, "bccac9", 2, (1.3, 0.4, 0.55), f))
    mesh("t", [(-0.22, 0, 0), (-0.45, 0, 0.16), (-0.45, 0, -0.16)], [(0, 1, 2)], "82979f", f)
    rings = [ident(cyl(x + d, y, -0.846, 0.34, 0.34, 0.004, "7fbcbf", 18), 224, 160, 240) for d in (-0.7, 0.7)]

    def leap(t):
        u = ((t / N + late) % 1) * 5
        up = 0 <= u <= 1
        f.location = (x - 0.7 + 1.4 * u, y, -1.0 + 1.5 * math.sin(math.pi * u)) if up else (x, y, -3)
        f.rotation_euler.y = -0.9 + 1.8 * u if up else 0
        for o, start in zip(rings, (0, 1)):
            k = u - start
            o.scale = (0.4 + k, 0.4 + k, 1) if 0 <= k < 1.2 else (0, 0, 0)

    ANIM.append(leap)


def bicycle():
    e = joint(0, 0, 0, None)
    for a in (-0.42, 0.42):
        o = cyl(0.02, a, 0.27, 0.27, 0.27, 0.04, "1f2a36", 16, e)
        o.rotation_euler.y = -math.pi / 2
        o = cyl(0.03, a, 0.27, 0.2, 0.2, 0.05, "bccac9", 16, e)
        o.rotation_euler.y = -math.pi / 2
    boxes(
        [
            (-0.02, -0.4, 0.42, 0.04, 0.75, 0.05),
            (-0.02, -0.25, 0.25, 0.04, 0.06, 0.45),
            (-0.02, 0.32, 0.25, 0.04, 0.05, 0.6),
            (-0.2, 0.32, 0.82, 0.4, 0.05, 0.04),
        ],
        "c9665f",
        e,
    )
    p = person(0, -0.22, 0.28, "3f8f86", rot=0, parent=e, skin="c98f6b", hair="2a232e", look=3)
    e["rider"] = p.name
    return e


def pedal(e, t, u, i):
    p = bpy.data.objects[e["rider"]]
    a = math.tau * t / N * 7
    bend(
        p,
        thigh_l=0.95 + 0.4 * math.sin(a),
        thigh_r=0.95 - 0.4 * math.sin(a),
        knee_l=-1.1 + 0.35 * math.cos(a),
        knee_r=-1.1 - 0.35 * math.cos(a),
        arm_l=1.0,
        arm_r=1.0,
        elbow_l=0.35,
        elbow_r=0.35,
    )


def rest(p, late=0.0):
    """Someone sitting: a turn of the head, a swinging foot."""

    def go(t):
        RIG[p.name]["head"].rotation_euler = (0.12 * swing(t, 1, late), 0, 0.45 * swing(t, 1, late + 0.3))
        bend(
            p,
            knee_l=-1.35 + 0.3 * swing(t, 2, late),
            arm_r=0.7 + 0.25 * max(0, swing(t, 1, late)),
            elbow_r=0.6 + 0.8 * max(0, swing(t, 1, late)),
        )

    ANIM.append(go)


def tree(x, y, z=0, s=1.0, c=("4d8a72", "3d7565", "66a083")):
    cyl(x, y, z, 0.16 * s, 0.1 * s, 1.5 * s, "6b625f", 7)
    late = rnd.random()
    for i in range(9):
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(0.2, 0.85) * s
        leaves = ball(
            x + r * math.cos(a),
            y + r * math.sin(a),
            z + rnd.uniform(1.5, 2.5) * s,
            rnd.uniform(0.42, 0.68) * s,
            c[i % 3],
            2,
            (1, 1, 0.8),
            jit=0.13,
        )
        ANIM.append(lambda t, o=leaves, x0=leaves.location.x, i=i: setattr(o.location, "x", x0 + 0.05 * swing(t, 1, late + i * 0.03)))


def palm(x, y, z=0, h=3.0):
    for i in range(7):
        cyl(x + 0.03 * i * i * 0.4, y, z + i * h / 7, 0.1, 0.085, h / 7 + 0.02, "8a8078" if i % 2 else "7a716b", 7)
    tx = x + 0.03 * 36 * 0.4
    for k in range(9):
        a = k * 6.28 / 9
        pts = [
            (tx + math.cos(a) * r, y + math.sin(a) * r, z + h + 0.35 * math.sin(r * 1.9) - 0.28 * r * r) for r in (0, 0.4, 0.8, 1.2, 1.55)
        ]
        w = [0.05, 0.2, 0.2, 0.14, 0.02]
        px, py = -math.sin(a), math.cos(a)
        vs = []
        for p, q in zip(pts, w):
            vs += [(p[0] - px * q, p[1] - py * q, p[2] - 0.08), p, (p[0] + px * q, p[1] + py * q, p[2] - 0.08)]
        frond = mesh(
            "fr",
            vs,
            [f for i in range(4) for f in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3), (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4))],
            "4d8a72" if k % 2 else "5f9c7c",
        )
        for v in frond.data.vertices:
            v.co -= Vector((tx, y, z + h))
        frond.location = (tx, y, z + h)
        ANIM.append(
            lambda t, o=frond, k=k: setattr(
                o, "rotation_euler", (0.07 * swing(t, 2, x * 0.1 + k * 0.05), 0.07 * swing(t, 1, x * 0.1 + k * 0.04), 0)
            )
        )


def belfry(x, y):
    BR, ST = "9c7472", "dcdcd2"
    box(x - 1.9, y - 1.9, 0, 3.8, 3.8, 0.25, "b8c0bd")

    def tier(w, z, h, arch):
        for ox, oy, a in ((x - w, y - w, 0), (x - w, y + w, -math.pi / 2)):
            wall(ox, oy, a, z, 2 * w, h, [(w - arch / 2, h * 0.12, arch, h * 0.6, True)], BR, 0.25)
            strip(ox, oy, a, w - arch / 2 - 0.1, 0.16, z + h * 0.1, 0.1, 0.1, h * 0.62, ST)
            strip(ox, oy, a, w + arch / 2, 0.16, z + h * 0.1, 0.1, 0.1, h * 0.62, ST)
            strip(ox, oy, a, 0, 0.2, z, 0.32, 0.3, h, ST)
            strip(ox, oy, a, 2 * w - 0.32, 0.2, z, 0.32, 0.3, h, ST)
            for i in range(int(h / 0.3)):
                strip(ox, oy, a, 0.4 + (i % 2) * 0.15, 0.135, z + 0.14 + i * 0.3, 0.3, 0.02, 0.1, "8a6467")
                strip(ox, oy, a, 2 * w - 0.8 + (i % 2) * 0.1, 0.135, z + 0.1 + i * 0.3, 0.3, 0.02, 0.1, "ae8784")
        box(x - w + 0.3, y - w + 0.3, z, 2 * w - 0.6, 2 * w - 0.6, h, "4a4c57")
        box(x - w - 0.18, y - w - 0.18, z + h, 2 * w + 0.36, 2 * w + 0.36, 0.2, ST)
        box(x - w - 0.28, y - w - 0.28, z + h + 0.2, 2 * w + 0.56, 2 * w + 0.56, 0.08, "eceade")

    tier(1.45, 0.25, 2.7, 0.75)
    for dx in (-1.35, 1.35):
        for dy in (-1.35, 1.35):
            cyl(x + dx, y + dy, 3.2, 0.12, 0.05, 0.7, "dcdcd2", 6)
    tier(1.05, 3.2, 2.2, 0.6)
    tier(0.85, 5.65, 1.7, 0.55)
    cyl(x, y, 7.6, 0.85, 0.75, 0.3, "dcdcd2", 8)
    ball(x, y, 7.85, 0.62, "7f9a9c", 3)
    boxes([(x - 0.03, y - 0.03, 8.4, 0.06, 0.06, 0.6), (x - 0.16, y - 0.03, 8.72, 0.32, 0.06, 0.06)], "3a4a54")


def jeepney(body="c9d1d3", stripe="d9764a", st2="2f7f8c"):
    e = bpy.data.objects.new("jeep", None)
    S.collection.objects.link(e)
    pr = [(-2.3, 0.3), (-2.3, 1.5), (-2.2, 1.62), (1.0, 1.62), (1.15, 1.5), (1.5, 1.0), (2.45, 0.86), (2.55, 0.7), (2.55, 0.3)]
    n = len(pr)
    w = 0.62
    mesh(
        "jb",
        [(a, -w, b) for a, b in pr] + [(a, w, b) for a, b in pr],
        [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)],
        body,
        e,
    )
    for s in (-1, 1):
        y = s * w

        def panel(x0, x1, z0, z1, m, d=0.012):
            boxes([(x0, y - d if s < 0 else y, z0, x1 - x0, d, z1 - z0)], m, e)

        panel(-2.1, 0.55, 1.0, 1.42, "34444f")
        panel(0.65, 1.05, 1.0, 1.4, "6f96a5")
        for i in range(6):
            panel(-2.1 + i * 0.53, -2.06 + i * 0.53, 1.0, 1.42, body, 0.02)
        for z, c in ((0.86, stripe), (0.72, st2), (0.58, stripe)):
            panel(-2.3, 2.4 if z < 0.8 else 1.55, z, z + 0.09, c, 0.02)
        for wx in (-1.45, 1.75):
            o = cyl(wx, y + s * 0.02, 0.28, 0.29, 0.29, 0.14, "2c333b", 14, e)
            o.rotation_euler.x = math.pi / 2 * -s
            o.location.y = y - s * 0.06
            o = cyl(wx, y + s * 0.1, 0.28, 0.14, 0.14, 0.02, "dfe6e6", 10, e)
            o.rotation_euler.x = math.pi / 2 * -s
            o.location.y = y + s * 0.085
    boxes([(-2.32, -0.66, 1.62, 3.4, 1.32, 0.06)], stripe, e)
    boxes([(-1.9, -0.5, 1.7, 1.0, 0.5, 0.24), (-0.6, -0.2, 1.7, 0.6, 0.6, 0.3)], "8a9a86", e)
    boxes([(-0.75, -0.55, 1.7, 0.5, 0.3, 0.2)], "4f7f96", e)
    sg = boxes([(-2.05, -0.66, 0.5, 3.3, 0.03, 0.47)], "f4f6f2", e)
    sign(f"LUGARITHM{sum(k.startswith('LUGARITHM') for k in SIGNS)}", sg, (1, 1, 0), (-1.95, -0.66, 0.93), scale=3)
    for i in range(8):
        boxes([(-2.1 + i * 0.4, -0.64, 1.68, 0.04, 0.04, 0.14), (-2.1 + i * 0.4, 0.6, 1.68, 0.04, 0.04, 0.14)], "e8eef0", e)
    boxes([(-2.1, -0.64, 1.8, 2.85, 0.04, 0.04), (-2.1, 0.6, 1.8, 2.85, 0.04, 0.04)], "e8eef0", e)
    mesh("ws", [(1.17, -0.5, 1.47), (1.17, 0.5, 1.47), (1.5, 0.5, 1.03), (1.5, -0.5, 1.03)], [(3, 2, 1, 0)], "6f96a5", e).location = (
        0.02,
        0,
        0.02,
    )
    boxes([(2.55, -0.55, 0.42, 0.04, 1.1, 0.22)], "eef2f2", e)
    boxes([(2.58, -0.5, 0.5, 0.03, 0.18, 0.14), (2.58, 0.32, 0.5, 0.03, 0.18, 0.14)], "fbf6d8", e)
    boxes([(2.5, -0.62, 0.28, 0.12, 1.24, 0.1)], "8b979d", e)
    return e


def house(x, y, w, d, h, wallc, roofc, axis=0):
    box(x, y, 0, w, d, h, wallc)
    o = 0.18
    if axis == 0:
        v = [
            (x - o, y - o, h),
            (x + w + o, y - o, h),
            (x + w + o, y + d + o, h),
            (x - o, y + d + o, h),
            (x - o, y + d / 2, h + d * 0.28),
            (x + w + o, y + d / 2, h + d * 0.28),
        ]
        f = [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5)]
    else:
        v = [
            (x - o, y - o, h),
            (x + w + o, y - o, h),
            (x + w + o, y + d + o, h),
            (x - o, y + d + o, h),
            (x + w / 2, y - o, h + w * 0.28),
            (x + w / 2, y + d + o, h + w * 0.28),
        ]
        f = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    mesh("hr", v, f, roofc)
    k = int((w if axis == 0 else d) / 0.34)
    for i in range(k):
        if axis == 0:
            q = x + i * 0.34
            r = [
                (q, y - o, h + 0.02),
                (q + 0.05, y - o, h + 0.02),
                (q + 0.05, y + d / 2, h + d * 0.28 + 0.02),
                (q, y + d / 2, h + d * 0.28 + 0.02),
            ]
        else:
            q = y + i * 0.34
            r = [
                (x - o, q, h + 0.02),
                (x + w / 2, q, h + w * 0.28 + 0.02),
                (x + w / 2, q + 0.05, h + w * 0.28 + 0.02),
                (x - o, q + 0.05, h + 0.02),
            ]
        mesh("rb", r, [(0, 1, 2, 3)], "%02x%02x%02x" % tuple(int(int(roofc[j : j + 2], 16) * 0.86) for j in (0, 2, 4)))
    for i in range(int(w / 0.9)):
        box(x + 0.3 + i * 0.9, y - 0.03, h * 0.45, 0.4, 0.05, 0.45, "4b6b7c")
    for i in range(int(d / 0.9)):
        box(x - 0.03, y + 0.3 + i * 0.9, h * 0.45, 0.05, 0.4, 0.45, "4b6b7c")


def world():
    box(-60, -5.2, -0.1, 120, 65, 0.1, "7f8b92")  # asphalt
    box(0 - 1.1, -1.1 - 0.0, 0, 60, 60, 0.12, "b7c0be")  # block sidewalk
    q = random.Random(1)
    for i in range(-16, 24):  # paving joints and setts
        pass
    boxes(
        [(i, -1.08, 0.121, 0.03, 1.0, 0.004) for i in range(-1, 24)] + [(-1.08, i, 0.121, 1.0, 0.03, 0.004) for i in range(-1, 24)],
        "9eaaa9",
    )
    boxes([(q.uniform(-14, 24), q.uniform(-4.4, -1.4), 0, 0.26, 0.14, 0.006) for _ in range(420)], "838d92")
    boxes([(q.uniform(-4.4, -1.4), q.uniform(-4, 24), 0, 0.14, 0.26, 0.006) for _ in range(300)], "838d92")
    boxes(
        [(i * 1.6 + 2, -2.85, 0.004, 0.8, 0.09, 0.004) for i in range(16)]
        + [(-2.85, i * 1.6 + 2, 0.004, 0.09, 0.8, 0.004) for i in range(16)],
        "e6eae6",
    )
    boxes(
        [(-1.75 - i * 0.46, -0.9, 0.004, 0.24, 1.7, 0.005) for i in range(5)]
        + [(-0.9, -1.75 - i * 0.46, 0.004, 1.7, 0.24, 0.005) for i in range(5)],
        "e6eae6",
    )
    # plaza side
    box(-40, -4.6, 0, 35.4, 60, 0.12, "b7c0be")
    box(-40, -4.0, 0.1, 34.7, 60, 0.05, "7ea087")
    boxes([(-30, 1.6, 0.12, 25.2, 1.3, 0.045), (-8.2, -4, 0.12, 1.2, 40, 0.045)], "c9cfca")
    boxes([(q.uniform(-16, -5.4), q.uniform(-3.8, 14), 0.15, 0.07, 0.07, 0.06) for _ in range(260)], "6b9178")
    # river side: quay, steps, water
    box(-40, -6.4, -0.1, 90, 1.9, 0.22, "b7c0be")
    sign("WALL", box(-40, -6.55, -1.0, 90, 0.2, 1.18, "f3ead8"), (0, 1, 0), (-15.4, -6.55, 0.02))
    ident(box(-40, -60, -0.95, 90, 53.5, 0.1, "3f8590"), 160, 224, 16)
    for i in range(-20, 30):
        cyl(i * 0.9, -6.25, 0.12, 0.05, 0.05, 0.5, "e8ece8", 6)
    box(-40, -6.29, 0.56, 90, 0.07, 0.07, "e8ece8")
    box(-40, -6.27, 0.34, 90, 0.04, 0.04, "e8ece8")


def wires():
    P = [(-1.0, 13.5), (-1.0, 8.3), (-1.0, 3.4), (3.4, -1.0), (8.6, -1.0), (13.8, -1.0)]
    for x, y in P:
        cyl(x, y, 0.1, 0.08, 0.06, 5.0, "7c7672", 7)
        d = (0.9, 0.06) if x == -1.0 else (0.06, 0.9)
        boxes([(x - d[0] / 2, y - d[1] / 2, 4.75, d[0], d[1], 0.07), (x - d[0] / 2, y - d[1] / 2, 4.4, d[0], d[1], 0.07)], "7c7672")
        cyl(x + 0.14, y - 0.14, 3.7, 0.15, 0.15, 0.4, "98a5a8", 9)
    for k in range(6):
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            o = (k % 3 - 1) * 0.32
            z = 4.84 - (k // 3) * 0.35
            pts = []
            for i in range(13):
                t = i / 12
                pts.append((x0 + (x1 - x0) * t + o, y0 + (y1 - y0) * t + o, z - (0.4 + 0.12 * k) * 4 * t * (1 - t) * 0.55))
            c = bpy.data.curves.new("wr", "CURVE")
            c.dimensions = "3D"
            c.bevel_depth = 0.017
            s = c.splines.new("POLY")
            s.points.add(12)
            for p, q in zip(s.points, pts):
                p.co = (*q, 1)
            reg(bpy.data.objects.new("wr", c), "3a444c")


def court(x, y, w, d, h):
    box(x, y, 0, w, d, h, "cfd6d2")
    box(x - 0.1, y - 0.1, h, w + 0.2, d + 0.2, 0.12, "e6ebe6")
    for i in range(int(w / 1.3)):
        box(x + 0.3 + i * 1.3, y - 0.04, 0.1, 0.95, 0.06, 1.7, "5a7f8c")
        [box(x + 0.32 + i * 1.3, y - 0.06, 0.3 + k * 0.25, 0.91, 0.03, 0.05, "4b6b7c") for k in range(6)]
        box(x + 0.35 + i * 1.3, y - 0.03, 2.4, 0.8, 0.05, 0.55, "4b6b7c")
    sign("SHUTTLESENSE", box(x + 0.45, y - 0.14, 2.25, 4.8, 0.1, 0.68, "eef2ee"), (0, 0, 1), (x + 0.62, y - 0.14, 2.8), scale=3)
    z = h + 0.12
    box(x + 0.5, y + 0.6, z, w - 1, d - 1.2, 0.02, "3f8a7a")
    X0, X1, Y0, Y1 = x + 1.0, x + w - 1.0, y + 1.1, y + d - 1.1
    L = []
    for yy in (Y0, Y0 + 0.3, Y1 - 0.3, Y1):
        L.append((X0, yy, z + 0.02, X1 - X0, 0.06, 0.01))
    m = (X0 + X1) / 2
    for xx in (X0, X0 + 0.5, m - 1.0, m + 1.0, X1 - 0.06):
        L.append((xx, Y0, z + 0.02, 0.06, Y1 - Y0, 0.01))
    L += [(X0, (Y0 + Y1) / 2, z + 0.02, m - 1 - X0, 0.06, 0.01), (m + 1, (Y0 + Y1) / 2, z + 0.02, X1 - m - 1, 0.06, 0.01)]
    boxes(L, "eef4f0")
    for yy in (Y0 - 0.1, Y1 + 0.05):
        cyl(m, yy, z, 0.04, 0.04, 1.05, "3a4a54", 6)
    boxes(
        [(m - 0.015, Y0 - 0.1, z + 0.55 + i * 0.11, 0.03, Y1 - Y0 + 0.15, 0.03) for i in range(5)]
        + [(m - 0.015, Y0 - 0.1 + i * 0.22, z + 0.55, 0.03, 0.03, 0.46) for i in range(int((Y1 - Y0) / 0.22) + 1)],
        "eef4f0",
    )
    a = person(X0 + 0.9, (Y0 + Y1) / 2 - 0.2, z, "d98a6a", "f0f2ee", rot=-math.pi / 2, s=1.1)
    b = person(X1 - 0.9, (Y0 + Y1) / 2 + 0.2, z, "3f6fa8", "f0f2ee", rot=math.pi / 2, s=1.1)
    for e in (a, b):
        racket(e)
    s = ball(0, 0, 0, 0.085, "ffffff", 2)
    ya, yb = (Y0 + Y1) / 2 - 0.2, (Y0 + Y1) / 2 + 0.2

    def f(t):
        p = (t / N * 2) % 1
        q = p * 2 if p < 0.5 else 2 - 2 * p
        s.location = (X0 + 1.1 + q * (X1 - X0 - 2.2), ya + (yb - ya) * q, z + 1.3 + 1.5 * math.sin(math.pi * q))
        for e, near, late in ((a, 1 - q, 0), (b, q, 0.5)):
            smash(e, near, t, z, late)

    ANIM.append(f)
    for i in range(int(w / 0.8) + 1):
        cyl(x + i * w / int(w / 0.8), y + d, z, 0.025, 0.025, 1.5, "8b979d", 5)
    boxes([(x, y + d - 0.01, z + 0.3 * k, w, 0.02, 0.02) for k in range(1, 6)], "8b979d")
    for i in (0, 2, 3):
        fan = person(x + 1 + i * 1.3, y + d - 0.45, z, ("5f9c8c", "8fa3ab", "c98f86", "4f7f96")[i], rot=math.pi)
        (hail if i % 2 else chat)(fan, i * 0.21)
    cyl(m, y + 0.35, z, 0.03, 0.03, 0.9, "3a4a54", 6)
    box(m - 0.13, y + 0.25, z + 0.9, 0.26, 0.2, 0.2, "3a4a54")  # tripod camera


def otter(x, y, z):
    e = bpy.data.objects.new("ot", None)
    S.collection.objects.link(e)
    e.location = (x, y, z)
    e.scale = (1.55,) * 3
    e.rotation_euler.z = math.radians(-20)
    B, Lc = "7d6d68", "d9cfc4"
    ball(0, 0, 0.02, 0.3, B, 3, (1.9, 1, 0.62), e)
    ball(0.05, 0, 0.12, 0.25, Lc, 3, (1.7, 0.78, 0.45), e)
    ball(-0.72, 0, 0.17, 0.24, B, 3, (1, 1.05, 0.9), e)
    ball(-0.78, 0, 0.27, 0.15, Lc, 2, (1, 1.1, 0.7), e)
    for s in (-1, 1):
        ball(-0.66, s * 0.2, 0.3, 0.06, B, 1, parent=e)
        ball(-0.74, s * 0.09, 0.385, 0.03, "23262c", 1, parent=e)
        ball(0.7, s * 0.16, 0.16, 0.09, B, 2, (1.4, 0.8, 0.7), e)
        ball(0.05, s * 0.24, 0.2, 0.07, B, 2, (1, 1, 1), e)
    ball(-0.86, 0, 0.37, 0.04, "23262c", 1, parent=e)
    ball(1.0, 0, -0.02, 0.12, B, 2, (2.6, 0.9, 0.4), e)
    b = boxes([(-0.16, -0.27, 0.26, 0.2, 0.54, 0.03)], "3f6fa8", e)
    b.rotation_euler.y = -0.5
    b2 = boxes([(-0.15, -0.25, 0.29, 0.18, 0.5, 0.03)], "f6f8f4", e)
    b2.rotation_euler.y = -0.5
    rs = []
    for k in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.02, major_segments=36, minor_segments=4, location=(x, y, z - 0.03))
        rs.append(reg(bpy.context.object, "a9d3d3"))

    def f(t):
        e.location.z = z + 0.05 * math.sin(math.tau * t / N * 2)
        e.rotation_euler.x = 0.08 * math.sin(math.tau * t / N)
        for k, r in enumerate(rs):
            u = (t / N * 2 + k / 3) % 1
            r.scale = (0.9 + u * 1.1, 0.55 + u * 0.9, 0.5 * (1 - u) + 0.01)

    ANIM.append(f)


def board(x, y):
    for dx in (0.2, 3.4):
        cyl(x + dx, y + 0.1, -1, 0.05, 0.05, 1.0, "93857a", 6)
    sign("CLAYNOTES", box(x, y, -0.46, 3.7, 0.08, 0.66, "2c3b4a"), (1, 0, 1), (x + 0.16, y, 0.07), scale=3)


def paraw(x, y, z, sail=None):
    e = bpy.data.objects.new("pw", None)
    S.collection.objects.link(e)
    e.location = (x, y, z)
    e.rotation_euler.z = math.radians(6)
    st = [(-1.9, 0, 0.5), (-1.3, 0.2, 0.32), (0, 0.27, 0.26), (1.3, 0.2, 0.32), (1.9, 0, 0.55)]
    vs = []
    for a, w, h in st:
        vs += [(a, -w, h), (a * 0.92, 0, 0), (a, w, h)]
    mesh(
        "hull",
        vs,
        [
            f
            for i in range(4)
            for f in (
                (3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3),
                (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4),
                (3 * i, 3 * i + 3, 3 * i + 5, 3 * i + 2),
            )
        ],
        "eef2ee",
        e,
    )
    boxes([(-1.7, -0.24, 0.27, 3.4, 0.03, 0.08), (-1.7, 0.21, 0.27, 3.4, 0.03, 0.08)], "3f6fa8", e)
    for a in (-0.7, 0.7):
        boxes([(a, -1.15, 0.36, 0.05, 2.3, 0.05)], "9b8f80", e)
    for s in (-1.15, 1.1):
        boxes([(-1.4, s, 0.05, 2.8, 0.07, 0.07)], "9b8f80", e)
    cyl(0.2, 0, 0.3, 0.04, 0.025, 3.4, "9b8f80", 6, e)
    for i in range(6):  # striped sail
        z0, z1 = 0.75 + i * 0.46, 0.75 + (i + 1) * 0.46
        w0, w1 = 1.75 * (1 - i / 6.3), 1.75 * (1 - (i + 1) / 6.3)
        mesh(
            "sl",
            [(0.17, 0, z0), (0.17 - w0, 0.12, z0 + 0.06), (0.17 - w1, 0.12, z1 + 0.06), (0.17, 0, z1)],
            [(0, 1, 2, 3)],
            ("f1f4ef", "5fa3a0", "f1f4ef", "e3b9a0", "f1f4ef", "3f7fa6")[i],
            e,
        )
    hail(person(-1.0, 0, 0.2, "5f9c8c", sit=True, rot=math.pi * 0.8, parent=e, s=0.95), 0.3)
    if sail:  # cross the river once per loop, trailing a wake
        boxes([(-2.6, 0.1, 0.02, 0.8, 0.06, 0.01), (-3.3, -0.25, 0.02, 1.1, 0.06, 0.01), (-4.3, 0.3, 0.02, 0.7, 0.06, 0.01)], "d9ece9", e)
        ANIM.append(lambda t: setattr(e.location, "x", sail[0] + (sail[1] - sail[0]) * t / N))
    ANIM.append(
        lambda t: (
            setattr(e.location, "z", z + 0.06 * math.sin(math.tau * t / N + 1)),
            setattr(e.rotation_euler, "x", 0.05 * math.sin(math.tau * t / N)),
        )
    )


def truck(x, y, rot):
    e = bpy.data.objects.new("tr", None)
    S.collection.objects.link(e)
    e.location = (x, y, 0)
    e.rotation_euler.z = rot
    R = "b9554f"
    boxes([(-1.7, -0.6, 0.35, 2.5, 1.2, 1.05), (0.85, -0.6, 0.35, 0.95, 1.2, 1.15)], R, e)
    boxes([(-1.72, -0.62, 0.72, 2.55, 1.24, 0.13)], "eef2ee", e)
    boxes([(0.95, -0.62, 0.95, 0.55, 1.24, 0.4), (1.78, -0.5, 0.95, 0.04, 1.0, 0.42)], "6f96a5", e)
    boxes([(-1.5, -0.61, 0.98, 0.5, 1.22, 0.34), (-0.85, -0.61, 0.98, 0.5, 1.22, 0.34), (-0.2, -0.61, 0.98, 0.5, 1.22, 0.34)], "c7d0d2", e)
    boxes(
        [(-1.9, -0.28, 1.55, 3.2, 0.05, 0.06), (-1.9, 0.15, 1.55, 3.2, 0.05, 0.06)]
        + [(-1.8 + i * 0.28, -0.28, 1.55, 0.05, 0.45, 0.05) for i in range(11)],
        "dfe6e6",
        e,
    )
    for wx in (-1.15, 1.15):
        for s in (-1, 1):
            o = cyl(wx, s * 0.6, 0.32, 0.32, 0.32, 0.1, "2c333b", 14, e)
            o.rotation_euler.x = math.pi / 2
            o.location.y = s * 0.6 + 0.05
    sg = boxes([(-1.6, 0.61, 0.52, 2.3, 0.03, 0.44)], "fbfbf4", e)
    sign("RESQ", sg, (0, 1, 1), (0.1, 0.64, 0.88), True)
    l = boxes([(1.1, -0.45, 1.5, 0.2, 0.35, 0.13)], mat("4f8fd0", emit=0.6), e)
    l2 = boxes([(1.1, 0.1, 1.5, 0.2, 0.35, 0.13)], mat("e06058", emit=0.6), e)
    ANIM.append(lambda t: (setattr(l, "scale", (1, 1, 1 if t % 10 < 5 else 0.4)), setattr(l2, "scale", (1, 1, 1 if t % 10 >= 5 else 0.4))))
    return e


def lamp(x, y):
    cyl(x, y, 0.1, 0.05, 0.035, 2.1, "33614f", 6)
    cyl(x, y, 2.2, 0.1, 0.14, 0.26, "fbfbf4", 6)
    cyl(x, y, 2.46, 0.17, 0.02, 0.12, "33614f", 6)


def bench(x, y, rot=0):
    e = bpy.data.objects.new("be", None)
    S.collection.objects.link(e)
    e.location = (x, y, 0.14)
    e.rotation_euler.z = rot
    boxes([(-0.6, -0.15, 0.28, 1.2, 0.12, 0.05), (-0.6, 0.02, 0.28, 1.2, 0.12, 0.05), (-0.6, 0.16, 0.42, 1.2, 0.04, 0.22)], "9b8f80", e)
    boxes([(-0.5, -0.12, 0, 0.06, 0.26, 0.28), (0.44, -0.12, 0, 0.06, 0.26, 0.28)], "3b4d5e", e)


def bed(x, y, w, d):
    box(x, y, 0.12, w, d, 0.16, "d6dfdb")
    q = random.Random(x)
    boxes(
        [(x + 0.05 + q.random() * (w - 0.25), y + 0.05 + q.random() * (d - 0.25), 0.26, 0.14, 0.14, 0.16) for _ in range(int(w * d * 14))],
        "477f64",
    )
    for c in ("fbfbf4", "c9665f", "7db4c8"):
        boxes(
            [(x + 0.05 + q.random() * (w - 0.2), y + 0.05 + q.random() * (d - 0.2), 0.4, 0.1, 0.1, 0.1) for _ in range(int(w * d * 4))], c
        )


def dog(x, y, rot, c):
    e = bpy.data.objects.new("dg", None)
    S.collection.objects.link(e)
    e.location = (x, y, 0.13)
    e.rotation_euler.z = rot
    boxes(
        [
            (-0.25, -0.08, 0.18, 0.5, 0.16, 0.17),
            (0.2, -0.07, 0.3, 0.2, 0.14, 0.18),
            (0.38, -0.04, 0.32, 0.1, 0.08, 0.08),
            (-0.36, -0.02, 0.3, 0.14, 0.04, 0.05),
        ]
        + [(a, b, 0, 0.06, 0.05, 0.2) for a in (-0.22, 0.16) for b in (-0.08, 0.03)],
        c,
        e,
    )
    return e


def plaza():
    for x in (-15.5, -11.6, -4.95, 4.7, 12.6):
        lamp(x, -4.9 if x > -6 else -4.35)
    for x, r in ((-10.4, 0),):
        bench(x, 1.25, r)
    bench(-6.6, -1.6, -math.pi / 2)
    bed(-7.0, -3.5, 1.4, 1.0)
    bed(-11.8, -3.6, 2.6, 0.8)
    bed(-16.8, -3.6, 2.8, 0.8)
    bed(-10.6, 0.1, 2.0, 0.6)
    bed(-6.7, 3.2, 0.9, 1.6)
    for x, y, k in ((-9.3, -1.7, 0.95),):
        tree(x, y, 0.1, k)
    box(-12.6, -2.3, 0.16, 1.5, 1.1, 0.02, "fbfbf4")
    boxes([(-12.6 + i * 0.5, -2.3, 0.182, 0.25, 1.1, 0.004) for i in range(3)], "c9665f")
    box(-12.0, -1.9, 0.18, 0.35, 0.25, 0.2, "93857a")
    for i, (x, y, z, c, a) in enumerate(
        (
            (-12.9, -1.8, -0.1, "3f6fa8", -math.pi / 2),
            (-10.8, -1.6, -0.1, "ecc09a", math.pi / 2),
            (-10.4, 1.1, 0.16, "4f7f96", math.pi),
        )
    ):
        rest(person(x, y, z, c, sit=True, rot=a), i * 0.23)
    a = person(-16.0, -1.9, 0.13, "d98f6c", rot=-math.pi / 2, s=0.85)
    b = person(-13.9, -1.9, 0.13, "4c93b4", rot=math.pi / 2, s=0.85)
    f = ball(0, 0, 0, 0.13, "fbfbf4", 2)

    def kick(t):
        p = t / N * 2 % 1
        q = p * 2 if p < 0.5 else 2 - 2 * p
        f.location = (-15.7 + 1.5 * q, -1.9, 0.28 + 0.8 * math.sin(math.pi * q))
        for e, near, late in ((a, 1 - q, 0), (b, q, 0.5)):
            stride(e, math.tau * (t / N * 6 + late), 0.7)
            if near > 0.8:
                bend(e, thigh_r=1.3 * (near - 0.8) / 0.2, knee_r=-0.1)

    ANIM.append(kick)
    runner = person(0, 0, 0.13, "a8474a", s=0.85, look=3)
    ring = [(-9.6 + 1.15 * math.cos(k * math.tau / 10), -2.7 + 0.75 * math.sin(k * math.tau / 10)) for k in range(10)]
    stroll(runner, ring, power=1.5)
    g = dog(-7.9, -0.6, 0.6, "ab8580")

    def chase(t):  # the dog keeps a third of a lap behind the child
        x, y, a = along_path(ring + ring[:1], t / N - 0.3)
        g.location, g.rotation_euler.z = (x, y, 0.13 + 0.12 * abs(swing(t, 6))), a + math.pi / 2
        g.rotation_euler.y = 0.18 * swing(t, 12)

    ANIM.append(chase)
    for i in range(5):  # egrets over the river
        e = bpy.data.objects.new("eg", None)
        S.collection.objects.link(e)
        boxes([(-0.2, -0.04, 0, 0.42, 0.08, 0.07)], "fbfbf4", e)
        L = [mesh("wg", [(-0.08, 0, 0.06), (0.12, 0, 0.06), (0.04, sd * 0.5, 0.06)], [(0, 1, 2)], "fbfbf4", e) for sd in (-1, 1)]
        ANIM.append(
            lambda t, e=e, L=L, i=i: (
                setattr(e, "location", (-24 + 40 * ((t / N + 0.3) % 1) - (i % 3) * 0.9, -23 - (i - 2) * 0.8, 1.6 + (i % 2) * 0.3)),
                [setattr(w.rotation_euler, "x", (1 if k else -1) * 0.7 * math.sin(math.tau * t / N * 6 + i)) for k, w in enumerate(L)],
            )
        )


def station(x, y):
    """ResQ: a fire station with two bays, facing the side street."""
    w, d, h, R = 4.6, 3.8, 3.15, "b9554f"
    box(x, y, 0, w, d, h, "e4e9e6")
    boxes([(x - 0.06, y - 0.06, 0, w, d + 0.12, 0.3), (x - 0.12, y - 0.12, h, w + 0.24, d + 0.24, 0.16)], R)
    for b, open_ in ((0.25, 0.0), (2.05, 0.75)):  # one door is rolled halfway up
        boxes(
            [
                (x - 0.08, y + b - 0.1, 0, 0.1, 0.1, 2.05),
                (x - 0.08, y + b + 1.5, 0, 0.1, 0.1, 2.05),
                (x - 0.08, y + b - 0.1, 1.95, 0.1, 1.7, 0.12),
            ],
            "fbfbf4",
        )
        box(x - 0.03, y + b, 0, 0.05, 1.5, 1.95, "2c3b4a")
        for k in range(8):
            z = open_ + k * 0.25
            if z < 1.85:
                box(x - 0.06, y + b, z + 0.02, 0.05, 1.5, 0.22, R if k % 2 else "c9665f")
    sign("RESQ1", box(x - 0.16, y + 0.55, 2.2, 0.1, 2.7, 0.84, "fbfbf4"), (0, 1, 1), (x - 0.16, y + 2.94, 2.92), True, 4)
    tx, ty = x + 0.15, y + 2.35  # the hose tower
    box(tx, ty, h, 1.3, 1.3, 2.1, R)
    boxes(
        [(tx - 0.03, ty + 0.35, h + 0.5 + i * 0.7, 0.05, 0.6, 0.45) for i in range(2)]
        + [(tx + 0.35, ty - 0.03, h + 0.5 + i * 0.7, 0.6, 0.05, 0.45) for i in range(2)],
        "2c3b4a",
    )
    box(tx - 0.12, ty - 0.12, h + 2.1, 1.54, 1.54, 0.14, "fbfbf4")
    beacon = ball(tx + 0.65, ty + 0.65, h + 2.36, 0.2, mat("e06058", emit=0.6), 2)
    ANIM.append(lambda t: setattr(beacon, "scale", (1, 1, 1.2 if t % 10 < 5 else 0.7)))


def flag(x, y, z, colors, late=0.0):
    cyl(x, y, z, 0.035, 0.025, 1.0, "3a4a54", 6)
    for i in range(3):
        for k, c in enumerate(colors):
            o = box(0.2 * i, 0, 0, 0.2, 0.02, 0.17, c, joint(x, y, z + 0.62 + 0.17 * k, None))
            ANIM.append(lambda t, o=o, i=i: setattr(o.location, "z", 0.035 * i * swing(t, 4, late - i * 0.16)))


def town_hall(x, y):
    """ProcureChain: a small town hall in the plaza."""
    w, d, ST = 4.75, 2.5, "f4f6f2"
    for k in range(3):
        box(x - 0.45 + k * 0.15, y - 0.45 + k * 0.15, 0.1 + k * 0.1, w + 0.9 - k * 0.3, d + 0.7 - k * 0.3, 0.1, "d6dfdb")
    box(x + 0.35, y + 0.6, 0.4, w - 0.7, d - 0.7, 1.55, "c7d0d2")
    boxes(
        [(x + w / 2 - 0.35, y + 0.56, 0.4, 0.7, 0.06, 1.2)] + [(x + a, y + 0.56, 0.75, 0.45, 0.06, 0.7) for a in (0.75, w - 1.2)], "35607a"
    )
    for i in range(6):
        cyl(x + 0.2 + i * (w - 0.4) / 5, y + 0.15, 0.4, 0.13, 0.11, 1.55, ST, 10)
    for i in range(1, 3):
        cyl(x + 0.2, y + 0.15 + i * 1.05, 0.4, 0.13, 0.11, 1.55, ST, 10)
    sign("PROCURECHAIN", box(x - 0.02, y - 0.02, 1.95, w + 0.04, d, 0.66, ST), (1, 0.5, 0), (x + 0.2, y - 0.02, 2.49), scale=3)
    z, o, top = 2.61, 0.15, 1.0
    v = [
        (x - o, y - o, z),
        (x + w + o, y - o, z),
        (x + w + o, y + d + o, z),
        (x - o, y + d + o, z),
        (x + w / 2, y - o, z + top),
        (x + w / 2, y + d + o, z + top),
    ]
    mesh("ped", v[:2] + [v[4]], [(0, 1, 2)], ST)
    mesh("rf", v, [(1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5), (0, 3, 2, 1)], "5fa3a0")
    flag(x + w / 2, y + 0.2, z + top - 0.05, ("c9665f", "3f6fa8"))


def helmet(p, c="ecc09a"):
    head = RIG[p.name]["head"]
    soft(ball(0, 0, 0.27, 0.2, c, 2, (1, 1, 0.7), head))
    return p


def site(x, y):
    """The next project: a building going up behind the corner, with a crane at work."""
    w, d = 4.7, 3.3
    for z in (1.9, 3.8, 6.0):
        box(x, y, z, w, d, 0.16, "b5c2c4")
    boxes([(x + a, y + b, 0, 0.22, 0.22, 6.8) for a in (0.02, 1.5, 3.0, 4.46) for b in (0.02, 1.54, 3.06)], "a3adb0")
    boxes(
        [
            (x + a + 0.05 + k * 0.08, y + b + 0.1, 6.8, 0.03, 0.03, 0.25)
            for a in (0.02, 1.5, 3.0, 4.46)
            for b in (0.02, 3.06)
            for k in (0, 1)
        ],
        "8a6467",
    )
    box(x + 3.1, y + 0.05, 6.16, 1.4, 0.14, 0.5, "b98260")  # the first courses of brick
    boxes([(x + 3.1 + k * 0.28 + (r % 2) * 0.14, y + 0.03, 6.18 + r * 0.12, 0.02, 0.02, 0.1) for r in range(4) for k in range(5)], "dcdcd2")
    boxes(
        [(x - 0.35, y + a, 2.0, 0.06, 0.06, 4.6) for a in (0.0, 1.1, 2.2, 3.3)]
        + [(x - 0.35, y, z, 0.06, d, 0.06) for z in (4.3, 5.2, 6.2)],
        "9b8f80",
    )
    sign("NEXT PROJECT", box(x, y - 0.12, 5.24, w, 0.1, 0.72, "ecc09a"), (0.5, 0, 1), (x + 0.16, y - 0.12, 5.83), scale=3)
    for i, (a, b) in enumerate(((0.9, 0.7), (2.5, 1.0))):
        p = helmet(person(x + a, y + b, 6.16, ("4c93b4", "d98a6a")[i], rot=math.pi * (0.75, 1.1)[i], look=0))
        (hail if i else chat)(p, i * 0.4)
    cx, cy, cz, Y = x - 0.65, y + 2.6, 7.5, "e3b04b"
    box(cx - 0.13, cy - 0.13, 0, 0.26, 0.26, cz, Y)
    boxes([(cx - 0.15, cy - 0.15, 3 + k * 0.5, 0.3, 0.3, 0.06) for k in range(9)], "a08f8a")
    e = joint(cx, cy, cz, None)
    boxes([(-1.5, -0.08, 0, 6.2, 0.16, 0.12), (-0.1, -0.1, 0.12, 0.2, 0.2, 0.5)], Y, e)
    boxes([(-1.6, -0.18, -0.22, 0.6, 0.36, 0.3)], "8b979d", e)
    boxes([(0.15, -0.18, -0.36, 0.36, 0.36, 0.36)], "6f96a5", e)
    hook = joint(3.6, 0, 0, e)
    line = box(-0.015, -0.015, -1, 0.03, 0.03, 1, "3a4a54", hook)
    load = boxes([(-0.45, -0.12, 0, 0.9, 0.24, 0.2)], "c9665f", hook)

    def lift(t):
        e.rotation_euler.z = -math.pi / 4 + 0.16 * swing(t, 1)
        hook.location.x = 3.4 + 0.5 * swing(t, 1, 0.25)
        n = 0.75 + 0.25 * swing(t, 1, 0.1)
        line.scale.z, line.location.z, load.location.z = n, -n + 1 - 1, -n - 0.2
        line.location.z = -n

    ANIM.append(lift)


def dock(x, y):
    """Open water for what comes later: a small pier with a sign and a half-built hut."""
    w, d, z, B = 4.5, 1.9, -0.55, "9b8f80"
    boxes([(x + a, y + b, -1, 0.12, 0.12, 0.5) for a in (0.1, 1.5, 2.9, 4.28) for b in (0.06, 1.7)], "7a716b")
    for k in range(15):
        box(x + k * 0.3, y, z, 0.27, d, 0.08, "b09a86" if k % 3 else B)
    boxes([(x + a, y + 0.02, z, 0.08, 0.08, 0.5) for a in (0.3, 4.1)], "7a716b")
    sign("COMING SOON", box(x + 0.05, y - 0.06, z + 0.22, 4.35, 0.08, 0.68, "2c3b4a"), (0, 0.5, 1), (x + 0.22, y - 0.06, z + 0.77), scale=3)
    hx, hy = x + 2.5, y + 0.7
    boxes(
        [(hx + a, hy + b, z, 0.08, 0.08, 1.5) for a in (0, 1.6) for b in (0, 1.0)]
        + [(hx, hy, z + 1.45, 1.68, 0.06, 0.06), (hx, hy + 1.02, z + 1.45, 1.68, 0.06, 0.06)],
        B,
    )
    o, h = 0.2, z + 1.5
    mesh(
        "nipa",
        [
            (hx - o, hy + 1.08 + o, h - 0.1),
            (hx + 1.68 + o, hy + 1.08 + o, h - 0.1),
            (hx + 1.68 + o, hy + 0.54, h + 0.65),
            (hx - o, hy + 0.54, h + 0.65),
        ],
        [(0, 1, 2, 3), (3, 2, 1, 0)],
        "c4a276",
    )
    boxes([(hx + k * 0.4, hy - 0.1, h - 0.02, 0.05, 0.7, 0.05) for k in range(5)], B)
    rest(person(x + 0.9, y + 1.0, z + 0.0, "d98a6a", sit=True, rot=math.pi / 2, look=2), 0.4)
    rod = boxes([(0, 0, 0, 0.03, 0.03, 1.5)], "7a716b")
    rod.location = (x + 0.6, y + 1.0, z + 0.55)
    ANIM.append(lambda t: setattr(rod, "rotation_euler", (0, -0.95 + 0.06 * swing(t, 2), 0)))


def build():
    plaza()
    world()
    villanueva()
    wires()
    belfry(-8.9, 5.6)
    court(10.5, 0.1, 8.0, 5.0, 3.0)
    q = random.Random(7)
    wc, rc = ["c4cdca", "b5c2c4", "d3d3c9", "a9bcb9", "c0c6d0"], ["7f98a0", "9a8582", "6f8f8a", "a3adb0", "64808f", "8d9a92", "a08f8a"]
    for i in range(-1, 9):
        for j in range(-1, 9):
            x, y = 6.2 + i * 3.7 + q.uniform(-0.2, 0.2), 6.2 + j * 3.6 + q.uniform(-0.2, 0.2)
            if x < 5.4 or y < 5.4:
                continue
            look = (q.uniform(2.6, 3.3), q.uniform(2.5, 3.2), q.uniform(1.5, 3.4), q.choice(wc), q.choice(rc), q.randint(0, 1))
            if x > 10.6 or y > 9.4:  # that block is the building site
                house(x, y, *look)
    for j in range(1, 4):
        house(0.2, 10.2 + j * 4.2, 4.6, 3.8, 3.4 + (j % 2) * 0.6, wc[j], rc[j], 1)
    for i in range(3):
        house(19.4 + i * 4, 0.4, 3.6, 4.6, 3, wc[i], rc[i + 2], 0)
    for x, y, s in (
        (-5.9, 9.6, 1.1),
        (-13, 8.6, 1.25),
        (-12.4, 12.6, 1.2),
        (-6.4, 13.4, 1.15),
        (-6.1, 0.4, 1.0),
        (-11, 0.6, 1.1),
        (-15.5, 9.4, 1.3),
        (-9, 17, 1.3),
        (-14, 17, 1.3),
        (-17, 3, 1.2),
    ):
        tree(x, y, 0.1, s)
    for x in (-7.5, -1.6, 2.9, 14.2):
        palm(x, -5.6, 0.1, 2.7 + (x % 1))
    otter(-1.6, -8.8, -0.8)
    board(0.9, -8.5)
    paraw(2.4, -13.4, -0.86)
    paraw(0, -18.5, -0.86, sail=(-17.5, 5.5))
    truck(-1.95, 6.6, math.pi / 2)
    station(0.2, 10.2)
    town_hall(-16.9, -0.8)
    site(5.6, 5.6)
    dock(-13.0, -23.0)

    # three jeepneys share the route: each loop they roll on one place and pause, one of them at the stop
    def ride():
        e = joint(0, 0, 0, None)
        j = jeepney()
        j.parent = e
        j.rotation_euler.z = math.pi / 2
        for x in (-1.6, -0.9, -0.2):
            soft(ball(x, -0.45, 1.2, 0.17, HAIRS[int(x * 10) % 4], 2, parent=j))
        return e

    def rumble(e, t, u, i):
        j = e.children[0]
        j.location.z = 0.03 * (t % 2)
        j.rotation_euler.y = 0.02 * swing(t, 3)

    parade(ride, [(-3.75, 24), (-3.75, -3.75), (29.4, -3.75)], 3, pause=0.26, at=0.29, pose=rumble)
    hail(person(10.4, -5.0, 0.12, "4c93b4", rot=math.pi * 0.35))
    chat(person(11.1, -5.0, 0.12, "c98f86", rot=-math.pi / 2), 0.1)

    # joggers and cyclists along the river
    def jogger():
        return person(0, 0, 0.12, "c9665f", "2c3b4a", s=1.05, look=2, skin="c98f6b", hair="2a232e")

    parade(jogger, [(-24, -5.95), (24, -5.95)], 3, z=0.12, pose=lambda e, t, u, i: stride(e, math.tau * t / N * 9, 1.5))
    parade(bicycle, [(26, -2.0), (-2.85, -2.0), (-2.85, 26)], 2, at=0.12, pose=pedal)

    # shopping under the arcade
    shopper([(3.2, 0.7), (3.2, -0.6), (8.0, -0.6), (8.0, 0.7)], top="c98f86", look=1)
    shopper([(12.4, 0.0), (12.0, -0.7), (6.4, -0.75), (6.4, 0.7)], top="3f6fa8", look=0)
    shopper([(0.7, 9.4), (-0.6, 9.4), (-0.6, 4.2), (0.7, 4.2)], top="d3b48f", look=3)
    stroll(person(0, 0, 0.12, "8fa3ab", umb="d98a6a", look=1), [(-7.9, 3.4), (-7.9, 0.4), (-7.3, 0.4), (-7.3, 3.4)])
    stroll(person(0, 0, 0.12, "4f7f96", look=0), [(-5.1, 5.0), (-5.1, 8.0), (-5.5, 8.0), (-5.5, 5.0)])
    # neighbours on the balconies
    for i, (x, y, z, c, a, act) in enumerate(
        (
            (4.05, 0.3, 2.38, "ecc09a", math.pi, hail),
            (7.1, 0.3, 2.38, "5f9c8c", math.pi, chat),
            (0.3, 7.1, 4.28, "4c93b4", math.pi / 2, hail),
        )
    ):
        act(person(x, y, z, c, rot=a), i * 0.19)
    # talk by the water
    for i, (x, y, c, a) in enumerate(
        (
            (1.0, -5.3, "d98a6a", -math.pi / 2),
            (1.6, -5.3, "3f6fa8", math.pi / 2),
            (-0.7, -0.6, "c98f86", math.pi * 0.75),
        )
    ):
        chat(person(x, y, 0.12, c, rot=a), i * 0.5 + i * 0.07)
    for x, y, late in ((-5.2, -11.6, 0.1), (7.6, -9.4, 0.6)):
        fish(x, y, late)
    x0 = C + 1.55 * 2
    rest(person(x0 + 0.0, -1.55, 0.12, "4f7f96", sit=True, rot=-math.pi / 2), 0.2)
    rest(person(x0 + 2.5, -1.55, 0.12, "c98f86", sit=True, rot=math.pi / 2), 0.7)
    chat(person(x0 + 1.25, -0.5, 0.12, "3f8f86", rot=math.pi), 0.4)
    for x, y, c in ((-5.1, -2.2, "5fa3a0"), (12.4, -5.2, "c98f86")):  # vendor carts with umbrellas
        box(x, y, 0.45, 1.0, 0.6, 0.45, "e4e9e6")
        box(x - 0.02, y - 0.02, 0.7, 1.04, 0.64, 0.1, c)
        [cyl(x + a, y + 0.02, 0.3, 0.16, 0.16, 0.04, "2c333b", 10) for a in (0.2, 0.8)]
        cyl(x + 0.5, y + 0.3, 0.9, 0.025, 0.025, 1.0, "3a4a54", 5)
        cyl(x + 0.5, y + 0.3, 1.75, 0.9, 0.04, 0.38, c, 8)
        chat(person(x + 0.5, y + 0.95, 0.12, "8fa3ab", rot=math.pi), 0.3)
    for i in range(9):
        o = box(0.25 + 0, 6 + i * 0.5, 7.4, 0.02, 0.34, 0.4, ("e4e9e6", "6f96a5", "c98f86")[i % 3])
        ANIM.append(lambda t, o=o, i=i: setattr(o.rotation_euler, "y", 0.25 * math.sin(math.tau * t / N * 2 + i)))
    boxes([(0.25, 5.8, 7.8, 0.02, 4.8, 0.02), (0.25, 5.8, 6.3, 0.05, 0.05, 1.5), (0.25, 10.6, 6.3, 0.05, 0.05, 1.5)], "3a4a54")
    for i in range(110):  # light on the river
        x, y = rnd.uniform(-22, 16), rnd.uniform(-22, -7)
        o = box(x, y, -0.848, rnd.uniform(0.3, 1.1), 0.05, 0.004, rnd.choice(["7fbcbf", "66a7ad", "b5dcd9"]))
        ANIM.append(lambda t, o=o, p=rnd.random() * 6.28: setattr(o, "scale", (0.55 + 0.45 * math.sin(math.tau * t / N + p), 1, 1)))


def camera(cx, cy):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    S.collection.objects.link(cam)
    S.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = SPAN
    cam.data.clip_end = 300
    cam.rotation_euler = (math.radians(60), 0, math.radians(-45))
    d = Vector((1, 1, 0)).normalized() * math.sin(math.radians(60)) + Vector((0, 0, -math.cos(math.radians(60))))
    cam.location = Vector((cx, cy, 0)) - d * 90
    cam.data.shift_y = -60 / 640


def light():
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    S.collection.objects.link(s)
    s.data.energy = 3.1
    s.data.angle = 0.01
    s.data.color = (1, 0.985, 0.95)
    s.rotation_euler = (math.radians(50), 0, math.radians(-78))
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.50, 0.66, 0.82, 1)
    bg.inputs[1].default_value = 0.85


def setup():
    r = S.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = RX, RY, 100
    r.film_transparent = False
    r.dither_intensity = 0
    r.image_settings.file_format = "PNG"
    r.use_persistent_data = True
    S.view_settings.view_transform = "Standard"
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            p.compute_device_type = t
            p.get_devices()
            for d in p.devices:
                d.use = d.type == t
            break
        except Exception as ex:
            print(ex)
    S.cycles.device = "GPU"
    S.cycles.samples = 64
    S.cycles.pixel_filter_type = "BOX"
    S.cycles.filter_width = 0.01
    S.cycles.use_denoising = True
    S.cycles.denoiser = "OPENIMAGEDENOISE"
    S.cycles.denoising_prefilter = "ACCURATE"
    S.cycles.max_bounces = 3
    S.cycles.use_animated_seed = False
    S.display.render_aa = "OFF"
    S.display.shading.light = "FLAT"
    S.display.shading.color_type = "OBJECT"
    S.display.shading.show_object_outline = False


def shoot(t):
    for f in ANIM:
        f(t)
    bpy.context.view_layer.update()
    o = {}
    for k, (ob, at, col, down) in SIGNS.items():
        v = world_to_camera_view(S, S.camera, ob.parent.matrix_world @ at if ob.parent else at)
        if k.startswith("LUGARITHM"):  # jeepneys turn a corner: letter them only when side on
            w = world_to_camera_view(S, S.camera, ob.parent.matrix_world @ (at + Vector((1, 0, 0))))
            slope = (v.y - w.y) * RY / max(1e-6, (w.x - v.x) * RX)
            down = slope > 0 if 0.44 < abs(slope) < 0.56 else None
        o[k] = [round(v.x * RX), round((1 - v.y) * RY), col, down, SCALE[k]]
    json.dump(o, open(f"{OUT}/s{t:02d}.json", "w"))
    S.render.engine = "CYCLES"
    S.render.filepath = f"{OUT}/c{t:02d}.png"
    bpy.ops.render.render(write_still=True)
    S.render.engine = "BLENDER_WORKBENCH"
    S.render.filepath = f"{OUT}/i{t:02d}.png"
    bpy.ops.render.render(write_still=True)


build()
camera(1.5, 1.5)
light()
setup()
bpy.context.view_layer.update()
A = {
    "cafe": (C + 1.55 * 3, -1.1, 2.75),
    "truck": (-3.5, 4.6, 2.6),
    "court": (14.5, 0.1, 2.9),
    "otter": (-1.2, -8.9, 0.4),
    "tower": (-8.9, 5.6, 5),
    "corner": (0.85, 0.85, 6.6),
    "boat": (6.4, -9.2, 1),
}
json.dump(
    {k: [round(v.x * RX), round((1 - v.y) * RY)] for k, v in ((k, world_to_camera_view(S, S.camera, Vector(p))) for k, p in A.items())},
    open(f"{OUT}/anchors.json", "w"),
)
for t in (range(int(args[1]) if len(args) > 1 else 0, int(args[2]) if len(args) > 2 else N) if args[0] == "all" else [int(args[0])]):
    shoot(t)
print("done", len(S.objects))
