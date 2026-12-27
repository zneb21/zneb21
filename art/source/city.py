"""Calle Real corner, modelled in Blender and rendered at pixel size (one sample position per pixel, no smoothing).
blender -b -P art/source/city.py -- <frame|all> [frames]"""

import bpy, math, random, sys, json, os
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r")
os.makedirs(OUT, exist_ok=True)
RX, RY, SPAN, N = 640, 620, 27.5, 48
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else ["6"]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
rnd = random.Random(4)
MATS = {}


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


def sign(key, ob, col, at, down=False):
    ob.color = (*col, 1)
    SIGNS[key] = (ob, Vector(at), [int(c * 255) for c in col], down)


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
    sign("CAFE NAHUM", box(q0, -0.42, 2.32, 2.8, 0.08, 0.5, "24473f"), (1, 0, 0), (q0 + 0.12, -0.42, 2.72))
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


def person(x, y, z, top, leg="394b5c", hair="2d2a33", rot=0, s=1.0, sit=False, parent=None, umb=None, skin="c79a86"):
    e = bpy.data.objects.new("p", None)
    S.collection.objects.link(e)
    e.location = (x, y, z)
    e.rotation_euler.z = rot
    e.scale = (s, s, s)
    if parent:
        e.parent = parent
    if sit:
        boxes(
            [
                (-0.12, 0, 0.3, 0.1, 0.32, 0.11),
                (0.02, 0, 0.3, 0.1, 0.32, 0.11),
                (-0.12, 0.24, 0, 0.1, 0.1, 0.34),
                (0.02, 0.24, 0, 0.1, 0.1, 0.34),
            ],
            leg,
            e,
        )
    else:
        boxes([(-0.12, -0.05, 0, 0.1, 0.12, 0.42), (0.02, -0.05, 0, 0.1, 0.12, 0.42)], leg, e)
    boxes([(-0.15, -0.09, 0.4, 0.3, 0.2, 0.4)], top, e)
    boxes([(-0.23, -0.05, 0.44, 0.08, 0.12, 0.33), (0.15, -0.05, 0.44, 0.08, 0.12, 0.33)], top, e)
    ball(0, 0, 0.95, 0.16, skin, 2, parent=e)
    ball(0, -0.03, 1.0, 0.175, hair, 2, (1, 0.95, 0.85), e)
    if umb:
        cyl(0.2, 0.08, 0.5, 0.015, 0.015, 0.95, "3a4a54", 5, e)
        cyl(0.2, 0.08, 1.35, 0.55, 0.03, 0.25, umb, 8, e)
    return e


def tree(x, y, z=0, s=1.0, c=("4d8a72", "3d7565", "66a083")):
    cyl(x, y, z, 0.16 * s, 0.1 * s, 1.5 * s, "6b625f", 7)
    for i in range(9):
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(0.2, 0.85) * s
        ball(
            x + r * math.cos(a),
            y + r * math.sin(a),
            z + rnd.uniform(1.5, 2.5) * s,
            rnd.uniform(0.42, 0.68) * s,
            c[i % 3],
            2,
            (1, 1, 0.8),
            jit=0.13,
        )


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
        mesh(
            "fr",
            vs,
            [f for i in range(4) for f in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3), (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4))],
            "4d8a72" if k % 2 else "5f9c7c",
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
    sign("LUGARITHM", sg, (1, 1, 0), (-1.8, -0.66, 0.87))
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
    box(-40, -60, -0.95, 90, 53.5, 0.1, "3f8590")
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


ANIM = []


def court(x, y, w, d, h):
    box(x, y, 0, w, d, h, "cfd6d2")
    box(x - 0.1, y - 0.1, h, w + 0.2, d + 0.2, 0.12, "e6ebe6")
    for i in range(int(w / 1.3)):
        box(x + 0.3 + i * 1.3, y - 0.04, 0.1, 0.95, 0.06, 1.7, "5a7f8c")
        [box(x + 0.32 + i * 1.3, y - 0.06, 0.3 + k * 0.25, 0.91, 0.03, 0.05, "4b6b7c") for k in range(6)]
        box(x + 0.35 + i * 1.3, y - 0.03, 2.4, 0.8, 0.05, 0.55, "4b6b7c")
    sign("SHUTTLESENSE", box(x + 0.75, y - 0.12, 2.32, 3.3, 0.1, 0.56, "eef2ee"), (0, 0, 1), (x + 0.93, y - 0.12, 2.77))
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
    a = person(X0 + 0.9, (Y0 + Y1) / 2 - 0.2, z, "d98a6a", "f0f2ee", rot=-math.pi / 2)
    b = person(X1 - 0.9, (Y0 + Y1) / 2 + 0.2, z, "3f6fa8", "f0f2ee", rot=math.pi / 2)
    for e in (a, b):
        r = cyl(0.3, 0.3, 0.95, 0.015, 0.015, 0.35, "3a4a54", 5, e)
        r2 = cyl(0.3, 0.3, 1.3, 0.13, 0.13, 0.03, "eef4f0", 10, e)
        r2.rotation_euler.x = 1.2
    s = ball(0, 0, 0, 0.085, "ffffff", 2)
    ya, yb = (Y0 + Y1) / 2 - 0.2, (Y0 + Y1) / 2 + 0.2

    def f(t):
        p = (t / N * 2) % 1
        q = p * 2 if p < 0.5 else 2 - 2 * p
        s.location = (X0 + 1.1 + q * (X1 - X0 - 2.2), ya + (yb - ya) * q, z + 1.3 + 1.5 * math.sin(math.pi * q))
        a.location.z = z + (0.14 if q < 0.1 else 0)
        b.location.z = z + (0.14 if q > 0.9 else 0)

    ANIM.append(f)
    for i in range(int(w / 0.8) + 1):
        cyl(x + i * w / int(w / 0.8), y + d, z, 0.025, 0.025, 1.5, "8b979d", 5)
    boxes([(x, y + d - 0.01, z + 0.3 * k, w, 0.02, 0.02) for k in range(1, 6)], "8b979d")
    for i in range(4):
        person(x + 1 + i * 1.3, y + d - 0.45, z, ("5f9c8c", "8fa3ab", "c98f86", "4f7f96")[i], rot=math.pi)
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
    for dx in (0.2, 2.2):
        cyl(x + dx, y + 0.1, -1, 0.05, 0.05, 1.0, "93857a", 6)
    sign("CLAYNOTES", box(x, y, -0.42, 2.45, 0.08, 0.52, "2c3b4a"), (1, 0, 1), (x + 0.13, y, 0.02))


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
    person(-1.0, 0, 0.2, "5f9c8c", sit=True, rot=-math.pi / 2, parent=e, s=0.9)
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
    ANIM.append(lambda t: (setattr(l, "scale", (1, 1, 1 if t % 12 < 6 else 0.4)), setattr(l2, "scale", (1, 1, 1 if t % 12 >= 6 else 0.4))))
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
    for x, r in ((-10.4, 0), (-13.2, 0), (-16.0, 0)):
        bench(x, 1.25, r)
    bench(-6.6, -1.6, -math.pi / 2)
    bed(-7.0, -3.5, 1.4, 1.0)
    bed(-11.8, -3.6, 2.6, 0.8)
    bed(-16.8, -3.6, 2.8, 0.8)
    bed(-10.6, 0.1, 2.0, 0.6)
    bed(-6.7, 3.2, 0.9, 1.6)
    for x, y, k in ((-14.4, -0.6, 1.05), (-17.6, 0.2, 1.2), (-9.3, -1.7, 0.95)):
        tree(x, y, 0.1, k)
    box(-12.6, -2.3, 0.16, 1.5, 1.1, 0.02, "fbfbf4")
    boxes([(-12.6 + i * 0.5, -2.3, 0.182, 0.25, 1.1, 0.004) for i in range(3)], "c9665f")
    box(-12.0, -1.9, 0.18, 0.35, 0.25, 0.2, "93857a")
    person(-12.9, -1.8, 0.02, "3f6fa8", sit=True, rot=-math.pi / 2, s=0.95)
    person(-10.8, -1.6, 0.02, "ecc09a", sit=True, rot=math.pi / 2, s=0.95)
    person(-10.4, 1.1, 0.16, "4f7f96", sit=True, rot=math.pi)
    person(-13.5, 1.1, 0.16, "c98f86", sit=True, rot=math.pi)
    person(-12.9, 1.1, 0.16, "5f9c8c", sit=True, rot=math.pi)
    a, b = person(-16.0, -1.9, 0.13, "d98f6c", rot=-math.pi / 2, s=0.75), person(-13.9, -1.9, 0.13, "4c93b4", rot=math.pi / 2, s=0.75)
    f = ball(0, 0, 0, 0.13, "fbfbf4", 2)

    def kick(t):
        p = t / N * 2 % 1
        q = p * 2 if p < 0.5 else 2 - 2 * p
        f.location = (-15.7 + 1.5 * q, -1.9, 0.28 + 0.8 * math.sin(math.pi * q))
        a.location.z = 0.13 + (0.1 if q < 0.1 else 0)
        b.location.z = 0.13 + (0.1 if q > 0.9 else 0)

    ANIM.append(kick)
    g = dog(-7.9, -0.6, 0.6, "ab8580")
    dog(3.0, -0.75, -0.3, "e4e9e6")
    ANIM.append(
        lambda t: setattr(
            g,
            "location",
            (
                -7.9 + 0.5 * math.sin(math.tau * t / N),
                -0.6 + 0.3 * math.cos(math.tau * t / N),
                0.13 + 0.05 * abs(math.sin(math.tau * t / N * 6)),
            ),
        )
    )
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
            house(x, y, q.uniform(2.6, 3.3), q.uniform(2.5, 3.2), q.uniform(1.5, 3.4), q.choice(wc), q.choice(rc), q.randint(0, 1))
    for j in range(4):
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
    paraw(0, -26.5, -0.86, sail=(-25.5, -3.5))
    truck(-3.5, 4.6, math.pi / 2)
    j = jeepney()

    # GitHub starts every GIF at its own moment, so nothing that moves may cross a tile edge.
    # The jeepney waits at its stop with the engine running; the travelling is done on the river.
    def idle(t):
        j.location = (8.7, -3.6, 0.03 * (t % 2))
        j.rotation_euler.x = 0.012 * math.sin(math.tau * t / N * 6)

    ANIM.append(idle)
    caller = person(10.5, -5.0, 0.12, "4c93b4", rot=math.pi)
    ANIM.append(lambda t: setattr(caller.location, "z", 0.12 + 0.22 * abs(math.sin(math.tau * t / N * 3))))
    for x, c in ((11.1, "c98f86"), (11.6, "5f9c8c")):
        person(x, -5.0, 0.12, c, rot=math.pi)

    # street life
    people = [
        (-0.5, -0.5, "c98f86", 2.3, None),
        (2.2, -0.6, "5f9c8c", 1.2, None),
        (8.9, -0.5, "e4e9e6", -1.4, "4f8f97"),
        (11.2, -0.65, "3f6fa8", 1.5, None),
        (-0.6, 5.4, "d3b48f", 0, None),
        (-0.5, 9.6, "5a6f9a", 3.1, "d98a6a"),
        (-5.0, 3.2, "8fa3ab", -1.2, None),
        (-7.6, 1.6, "c98f86", 0.5, None),
        (-7.4, 5.2, "4f7f96", 2.9, None),
        (1.0, -5.3, "d98a6a", 0.4, None),
        (1.5, -5.25, "3f6fa8", -0.4, None),
        (9.6, -5.4, "5f9c8c", 3.1, None),
        (-8.6, 2.6, "e4e9e6", 0, None),
    ]
    for x, y, c, r, u in people:
        person(x, y, 0.12, c, rot=r, umb=u)
    x0 = C + 1.55 * 2
    person(x0 + 0.0, -1.55, 0.12, "4f7f96", sit=True, rot=-math.pi / 2)
    person(x0 + 2.5, -1.55, 0.12, "c98f86", sit=True, rot=math.pi / 2)
    person(x0 + 1.25, -0.5, 0.12, "3f8f86", rot=math.pi)
    walkers = [
        (person(0, 0, 0.12, "d3b48f", rot=-math.pi / 2), 3.0, 1.0, -5.0),
        (person(0, 0, 0.12, "6f7fa8", rot=math.pi / 2), 12.0, -1.0, -5.9),
    ]
    for w, sx, dr, yy in walkers:
        ANIM.append(
            lambda t, w=w, sx=sx, dr=dr, yy=yy: setattr(
                w, "location", (sx + dr * 0.5 * math.sin(math.tau * t / N), yy, 0.12 + 0.03 * abs(math.sin(math.tau * t / N * 8)))
            )
        )
    for x, y, c in ((-5.1, -2.2, "5fa3a0"), (12.4, -5.2, "c98f86")):  # vendor carts with umbrellas
        box(x, y, 0.45, 1.0, 0.6, 0.45, "e4e9e6")
        box(x - 0.02, y - 0.02, 0.7, 1.04, 0.64, 0.1, c)
        [cyl(x + a, y + 0.02, 0.3, 0.16, 0.16, 0.04, "2c333b", 10) for a in (0.2, 0.8)]
        cyl(x + 0.5, y + 0.3, 0.9, 0.025, 0.025, 1.0, "3a4a54", 5)
        cyl(x + 0.5, y + 0.3, 1.75, 0.9, 0.04, 0.38, c, 8)
        person(x + 0.5, y + 0.95, 0.12, "8fa3ab", rot=math.pi)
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
        o[k] = [round(v.x * RX), round((1 - v.y) * RY), col, down]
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
