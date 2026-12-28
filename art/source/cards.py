"""Small scenes for the cards below the street, built with the same parts and light.

blender -b -P art/source/cards.py -- <scene> [frame ...]
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
exec(
    open(os.path.join(HERE, "city.py"), encoding="utf-8")
    .read()
    .split("\nbuild()\ncamera(")[0]
    .replace("abspath(__file__)", f"abspath({__file__!r})")
)
N = 30
PI = math.pi
TOWARD = PI * 0.75  # facing the camera


def empty(x=0, y=0, z=0, rot=0, parent=None):
    e = bpy.data.objects.new("e", None)
    S.collection.objects.link(e)
    e.location = (x, y, z)
    e.rotation_euler.z = rot
    e.parent = parent
    return e


def folk(x, y, z, top, rot=TOWARD, **k):
    return person(x, y, z, top, rot=rot, **k)


def wave(t, n=1, p=0.0):
    return math.sin(math.tau * (t / N * n + p))


def claynotes():
    otter(0.1, -0.1, 0.05)
    for x, y, r in ((-2.5, 0.9, 0.42), (-1.9, 1.35, 0.3), (2.6, 0.7, 0.4), (-0.7, -2.1, 0.34), (-1.2, -2.3, 0.22)):
        cyl(x, y, 0, r, r, 0.04, "65a07a", 14)
    cyl(2.6, 0.7, 0.04, 0.2, 0.1, 0.14, "fbfbf4", 7)
    raft = empty(-0.6, 1.7, 0.02)
    boxes([(-0.75, -0.5, 0, 1.5, 1.0, 0.1)], "ab8580", raft)
    for i, (c, w) in enumerate((("a8474a", 1.1), ("245a80", 1.0), ("ecc09a", 1.05), ("477f64", 0.9))):
        boxes([(-w / 2, -0.35, 0.1 + i * 0.17, w, 0.7, 0.16)], c, raft)
        boxes([(-w / 2 + 0.03, -0.37, 0.13 + i * 0.17, w - 0.09, 0.04, 0.1)], "fbfbf4", raft)
    ANIM.append(lambda t: setattr(raft.location, "z", 0.02 + 0.05 * wave(t, 1, 0.3)))
    for i, (x, y, c) in enumerate(((-2.5, -1.0, "c9665f"), (1.7, 1.5, "245a80"), (0.9, -2.3, "477f64"))):
        k = empty(x, y, 0.75, -PI / 4 + 0.25 * (i - 1))
        boxes([(-0.42, -0.02, -0.28, 0.84, 0.04, 0.56)], "fbfbf4", k)
        boxes(
            [(-0.32, -0.035, 0.08, 0.64, 0.01, 0.09), (-0.32, -0.035, -0.06, 0.45, 0.01, 0.05), (-0.32, -0.035, -0.16, 0.54, 0.01, 0.05)],
            c,
            k,
        )
        boxes([(-0.42, 0.021, -0.28, 0.84, 0.01, 0.56)], c, k)

        def flip(t, k=k, i=i):
            u = ((t / N + i / 3) % 1) * 3
            k.rotation_euler.x = math.tau * (u * u * (3 - 2 * u)) if u < 1 else 0
            k.location.z = 0.75 + 0.07 * wave(t, 1, i / 3)

        ANIM.append(flip)


def cafe():
    box(-2.3, -1.7, 0, 4.6, 3.6, 0.14, "d6dfdb")
    boxes([(-2.3 + i * 0.46, -1.7 + j * 0.45, 0.141, 0.46, 0.45, 0.004) for i in range(10) for j in range(8) if (i + j) % 2], "9fb1b5")
    for args_ in ((-2.3, 1.9, 0.14, 4.75, 0.15, 2.3), (2.3, -1.7, 0.14, 0.15, 3.6, 2.3)):
        box(*args_, "fbfbf4")
    box(-2.3, 1.86, 0.14, 4.6, 0.04, 0.85, "245a80")
    box(2.26, -1.7, 0.14, 0.04, 3.6, 0.85, "245a80")
    box(-1.9, 1.84, 1.2, 1.6, 0.06, 0.9, "24473f")
    boxes(
        [(-1.75, 1.82, 1.9 - i * 0.16, (1.1, 0.7, 0.95, 0.8)[i], 0.02, 0.05) for i in range(4)]
        + [(-0.55, 1.82, 1.9 - i * 0.16, 0.14, 0.02, 0.05) for i in range(4)],
        "d6dfdb",
    )
    box(0.2, 1.55, 1.45, 1.8, 0.35, 0.06, "ab8580")
    for i in range(6):
        cyl(0.4 + i * 0.28, 1.7, 1.51, 0.08, 0.1, 0.16, ("a9d0d6", "fbfbf4", "d98f6c")[i % 3], 8)
    for y in (-0.9, 0.5):
        wall_window = box(2.24, y, 1.15, 0.05, 0.9, 0.85, "7db4c8")
        boxes([(2.21, y + 0.43, 1.15, 0.05, 0.05, 0.85), (2.21, y, 1.55, 0.05, 0.9, 0.05)], "fbfbf4")
    box(-1.3, 0.35, 0.14, 3.2, 0.65, 0.8, "24473f")
    boxes([(-1.2 + i * 0.4, 0.33, 0.24, 0.3, 0.03, 0.6) for i in range(8)], "33614f")
    box(-1.38, 0.28, 0.94, 3.36, 0.8, 0.07, "fbfbf4")
    box(1.1, 0.45, 1.01, 0.65, 0.5, 0.55, "9fb1b5")
    boxes([(1.15, 0.42, 1.2, 0.55, 0.04, 0.1), (1.2, 0.4, 1.4, 0.08, 0.05, 0.06), (1.35, 0.4, 1.4, 0.08, 0.05, 0.06)], "2c3b4a")
    tab = empty(-0.1, 0.55, 1.01)
    tab.rotation_euler.x = -0.35
    boxes([(-0.38, 0, 0, 0.76, 0.05, 0.52)], "1f2a36", tab)
    boxes([(-0.33, -0.015, 0.05, 0.66, 0.02, 0.42)], "a9d0d6", tab)
    boxes([(-0.29 + i * 0.2, -0.03, 0.1 + j * 0.17, 0.15, 0.02, 0.12) for i in range(3) for j in range(2)], "245a80", tab)
    b = folk(0.35, 1.3, 0.14, "3a8790", s=1.15)
    c = folk(-0.75, -0.45, 0.14, "d98f6c", rot=-0.2, s=1.15)
    rest(folk(1.55, -1.15, 0.14, "667d8b", rot=PI / 2, sit=True, s=1.1))
    cyl(0.75, -1.0, 0.14, 0.04, 0.04, 0.6, "2c3b4a", 6)
    cyl(0.75, -1.0, 0.74, 0.42, 0.42, 0.05, "fbfbf4", 14)
    cyl(0.65, -1.05, 0.79, 0.07, 0.09, 0.13, "c9665f", 8)
    cyl(-1.85, -1.2, 0.14, 0.2, 0.26, 0.36, "c9665f", 9)
    for i in range(7):
        ball(-1.85 + 0.2 * math.cos(i * 0.9), -1.2 + 0.2 * math.sin(i * 0.9), 0.72 + (i % 3) * 0.17, 0.2, ("477f64", "65a07a")[i % 2], 1)
    for i, (l, y) in enumerate((("a8474a", -0.2), ("245a80", 0.6))):
        cyl(-0.6 + i * 1.2, 0.6, 2.05, 0.3, 0.1, 0.22, l, 10)
        cyl(-0.6 + i * 1.2, 0.6, 2.27, 0.015, 0.015, 0.5, "2c3b4a", 5)
    paper = empty(-0.72, 0.26, 0.98)
    strip_ = boxes([(-0.13, -0.03, -1, 0.26, 0.02, 1)], "fbfbf4", paper)
    marks = [boxes([(-0.09, -0.045, -0.1 - i * 0.11, (0.18, 0.12, 0.15)[i % 3], 0.01, 0.035)], "667d8b", paper) for i in range(6)]

    def sale(t):
        u = min(1, t / N * 1.6)
        strip_.scale.z = 0.12 + 0.68 * u
        for i, m in enumerate(marks):
            m.scale = (1, 1, 1) if 0.12 + i * 0.11 < strip_.scale.z else (0, 0, 0)
        # the barista taps the tablet, the customer waits, then takes the receipt
        bend(b, arm_r=1.15 + 0.25 * wave(t, 4), elbow_r=0.5, arm_l=0.8, elbow_l=0.9 + 0.2 * wave(t, 4, 0.5))
        RIG[b.name]["head"].rotation_euler = (0.18 + 0.08 * wave(t, 2), 0, 0.25 * wave(t, 1))
        reach = max(0, wave(t, 1, -0.55))
        bend(c, arm_r=0.2 + 1.5 * reach, elbow_r=0.3, arm_l=0.2 + 0.1 * wave(t, 2))
        RIG[c.name]["head"].rotation_euler = (0.1 * wave(t, 2), 0, 0.3 * wave(t, 1, 0.3))

    ANIM.append(sale)


def shuttlesense():
    box(-2.9, -1.6, 0, 5.8, 3.2, 0.14, "d6dfdb")
    box(-2.7, -1.4, 0.14, 5.4, 2.8, 0.015, "477f64")
    L = [(-2.4, y, 0.156, 4.8, 0.06, 0.008) for y in (-1.15, -0.95, 0.89, 1.09)] + [
        (x, -1.15, 0.156, 0.06, 2.3, 0.008) for x in (-2.4, -2.1, -0.8, 0.74, 2.04, 2.34)
    ]
    boxes(L + [(-2.4, -0.03, 0.156, 1.6, 0.06, 0.008), (0.8, -0.03, 0.156, 1.6, 0.06, 0.008)], "fbfbf4")
    for y in (-1.25, 1.2):
        cyl(0, y, 0.14, 0.05, 0.05, 1.25, "2c3b4a", 6)
    boxes(
        [(-0.015, -1.25, 0.75 + i * 0.12, 0.03, 2.45, 0.025) for i in range(5)]
        + [(-0.015, -1.25 + i * 0.175, 0.75, 0.03, 0.025, 0.5) for i in range(15)],
        "eef2ec",
    )
    boxes([(-0.03, -1.25, 1.26, 0.06, 2.45, 0.07)], "fbfbf4")
    a, b = folk(-1.8, -0.2, 0.15, "c9665f", -PI / 2 - 0.3, leg="fbfbf4", s=1.25), folk(
        1.75, 0.25, 0.15, "245a80", PI / 2 + 0.5, leg="fbfbf4", s=1.25
    )
    racket(a)
    racket(b)
    s = ball(0, 0, 0, 0.1, "fbfbf4", 2)

    def at(q):
        return (-1.5 + 3.0 * q, -0.2 + 0.45 * q, 1.35 + 1.25 * math.sin(PI * q))

    dots = [box(*(v - 0.03 for v in at(i / 12)), 0.06, 0.06, 0.06, "ecc09a") for i in range(1, 12)]
    for x, y, r in ((-0.25, -2.35, 0),):  # the camera that watches
        for k in range(3):
            leg = cyl(x, y, 1.0, 0.03, 0.03, 1.12, "2c3b4a", 5)
            leg.rotation_euler = (PI - 0.35, 0, k * math.tau / 3)
        box(x - 0.28, y - 0.2, 1.0, 0.56, 0.4, 0.38, "1f2a36")
        o = cyl(x, y + 0.2, 1.19, 0.14, 0.16, 0.22, "667d8b", 10)
        o.rotation_euler.x = -PI / 2
        rec = box(x - 0.22, y - 0.215, 1.24, 0.08, 0.02, 0.08, "c9665f")

    def rally(t):
        p = t / N
        q = p * 2 if p < 0.5 else 2 - 2 * p
        s.location = at(q)
        for i, o in enumerate(dots):
            k = (i + 1) / 12
            o.scale = (1, 1, 1) if (k < q if p < 0.5 else k > q) else (0, 0, 0)
        smash(a, 1 - q, t, 0.15)
        smash(b, q, t, 0.15, 0.5)
        rec.scale = (1, 1, 1) if t % 10 < 6 else (0, 1, 0)

    ANIM.append(rally)


def resq():
    e = truck(0.55, 0.85, PI)
    e.scale = (1.25,) * 3
    box(-3.0, -0.35, 0, 6.2, 0.12, 0.004, "c9665f")
    p = empty(-1.5, -1.25, 0, -PI / 4 + 0.32)
    boxes([(-0.72, 0, 0, 1.44, 0.16, 2.3)], "1f2a36", p)
    boxes([(-0.63, -0.02, 0.12, 1.26, 0.03, 2.05)], "fbfbf4", p)
    boxes([(-0.52, -0.035, 1.86, 0.7, 0.02, 0.12)], "3b4d5e", p)
    icons = []
    for i, c in enumerate(("a8474a", "2f769f", "477f64", "d98f6c")):
        k = empty(-0.29 + (i % 2) * 0.58, -0.03, 1.4 - (i // 2) * 0.62, parent=p)
        boxes([(-0.24, -0.03, -0.24, 0.48, 0.04, 0.48)], c, k)
        w = {
            0: [(-0.05, -0.05, -0.14, 0.1, 0.02, 0.28), (-0.12, -0.05, -0.14, 0.24, 0.02, 0.14)],
            1: [(-0.15, -0.05, -0.12, 0.3, 0.02, 0.06), (-0.15, -0.05, 0.0, 0.3, 0.02, 0.06)],
            2: [(-0.05, -0.05, -0.15, 0.1, 0.02, 0.3), (-0.15, -0.05, -0.05, 0.3, 0.02, 0.1)],
            3: [(-0.04, -0.05, -0.03, 0.08, 0.02, 0.18), (-0.04, -0.05, -0.15, 0.08, 0.02, 0.07)],
        }[i]
        boxes(w, "fbfbf4", k)
        icons.append(k)
    boxes([(-0.3, -0.035, 0.2, 0.6, 0.02, 0.1)], "9fb1b5", p)
    f = folk(-0.4, -1.75, 0, "ecc09a", rot=PI / 2 - 0.35, s=1.35)
    g = folk(2.1, -0.75, 0, "7b3338", s=1.25)
    hat = RIG[g.name]["head"]
    cyl(0, 0, 0.27, 0.27, 0.24, 0.04, "fbfbf4", 16, hat)
    soft(ball(0, 0, 0.29, 0.2, "fbfbf4", 3, (1, 1, 0.85), hat))
    for x, y in ((1.2, -1.7), (1.85, -1.75), (2.9, -0.4)):
        cyl(x, y, 0, 0.2, 0.2, 0.04, "d98f6c", 8)
        cyl(x, y, 0.04, 0.14, 0.03, 0.42, "d98f6c", 8)
        cyl(x, y, 0.18, 0.105, 0.075, 0.1, "fbfbf4", 8)

    def tap(t):
        for i, k in enumerate(icons):
            on = t * 4 // N == i
            k.scale = (1.18, 1.6, 1.18) if on and t * 4 % N < N / 2 else (1, 1, 1)
        press = max(0, wave(t, 4))
        bend(f, arm_r=1.25 + 0.35 * press, elbow_r=0.5 - 0.35 * press, arm_l=0.2, elbow_l=0.4)

    ANIM.append(tap)
    hail(g)


def lugarithm():
    box(-3.4, -1.25, 0, 6.8, 2.7, 0.1, "4e6373")
    box(-3.4, 1.45, 0, 6.8, 0.9, 0.18, "d6dfdb")
    box(-3.4, -1.4, 0, 6.8, 0.15, 0.18, "d6dfdb")
    dash = [box(0, -0.98, 0.1, 0.5, 0.09, 0.01, "fbfbf4") for _ in range(6)]
    j = jeepney(body="eef2ec")
    j.scale = (1.12,) * 3
    for i, (x, y, z, c) in enumerate(
        ((0.35, -0.3, 1.72, "245a80"), (0.35, 0.12, 1.72, "a8474a"), (0.35, -0.1, 2.04, "ecc09a"), (-1.75, 0.15, 1.72, "477f64"))
    ):
        boxes([(x, y, z, 0.4, 0.4, 0.31)], c, j)  # blocks of code for luggage
        boxes([(x + 0.1, y + 0.1, z + 0.31, 0.2, 0.2, 0.06)], c, j)
    palm(-2.6, 1.9, 0.18, 2.3)
    palm(2.7, 1.95, 0.18, 2.0)
    cyl(0.9, 1.85, 0.18, 0.04, 0.04, 2.6, "2c3b4a", 6)
    for z, d, c in ((2.45, 0, "fbfbf4"), (2.1, 0.18, "ecc09a")):
        boxes([(0.45 + d, 1.79, z, 0.95, 0.05, 0.26)], c)
    q = folk(1.75, 1.85, 0.18, "c9665f", s=1.15)

    def go(t):
        j.location = (-0.1, 0.1, 0.1 + 0.035 * (t % 2))
        j.rotation_euler.y = 0.012 * wave(t, 3)
        for i, o in enumerate(dash):
            x = -3.4 + ((i - t / N * 2) % 6) * 1.12
            o.location.x = x
            o.scale.x = max(0.001, min(1, (3.4 - x) / 0.5))

    ANIM.append(go)
    hail(q)


def procurechain():
    for i in range(4):
        box(-2.5 + i * 0.12, -0.75 + i * 0.16, i * 0.09, 5.0 - i * 0.24, 2.7 - i * 0.16, 0.09, ("bccac9", "d6dfdb")[i % 2])
    box(-2.0, 0.35, 0.36, 4.0, 1.4, 1.75, "fbfbf4")
    boxes([(-1.75 + i * 0.74, 0.32, 0.36 + 0.35, 0.4, 0.05, 0.95) for i in range(5) if i != 2], "245a80")
    box(-0.3, 0.31, 0.36, 0.6, 0.06, 1.2, "1c3f5c")
    for i in range(6):
        x = -1.75 + i * 0.7
        cyl(x, -0.02, 0.45, 0.13, 0.11, 1.55, "eef2ec", 10)
        boxes([(x - 0.17, -0.19, 0.36, 0.34, 0.34, 0.1), (x - 0.17, -0.19, 1.98, 0.34, 0.34, 0.1)], "eef2ec")
    box(-2.1, -0.28, 2.08, 4.2, 2.1, 0.22, "d6dfdb")
    mesh(
        "ped",
        [(-2.1, -0.28, 2.3), (2.1, -0.28, 2.3), (0, -0.28, 3.05), (-2.1, 1.82, 2.3), (2.1, 1.82, 2.3), (0, 1.82, 3.05)],
        [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5)],
        "5ba4a8",
    )
    mesh("tym", [(-1.65, -0.3, 2.38), (1.65, -0.3, 2.38), (0, -0.3, 2.95)], [(0, 1, 2)], "fbfbf4")
    cyl(0, 0.6, 2.9, 0.03, 0.03, 1.15, "2c3b4a", 5)
    fl = [
        (
            boxes([(0.03 + i * 0.12, 0.59, 3.82, 0.12, 0.02, 0.2)], "2f769f"),
            boxes([(0.03 + i * 0.12, 0.59, 3.62, 0.12, 0.02, 0.2)], "c9665f"),
        )
        for i in range(6)
    ]
    docs = []
    for i, x in enumerate((-2.3, -1.15, 0.0)):
        k = empty(x, -1.75, 0.0, -PI / 4 + 0.5)
        boxes([(-0.36, -0.03, 0, 0.72, 0.06, 0.95)], "fbfbf4", k)
        boxes(
            [(-0.26, -0.045, 0.74, 0.35, 0.02, 0.09)]
            + [(-0.26, -0.045, 0.58 - n * 0.13, (0.5, 0.42, 0.5)[n], 0.02, 0.05) for n in range(3)],
            "667d8b",
            k,
        )
        st = boxes([(0.06, -0.06, 0.08, 0.22, 0.03, 0.18)], "a8474a", k)
        docs.append((k, st))
    for x in (-1.72, -0.57):
        for d in (-0.14, 0.0, 0.14):
            boxes([(x + d - 0.08, -1.79, 0.42, 0.13, 0.08, 0.13)], "ecc09a")
    chat(folk(1.2, -1.45, 0, "d98f6c", rot=TOWARD - 0.7, s=1.3))
    chat(folk(2.1, -1.15, 0, "3a8790", rot=TOWARD + 0.7, s=1.3), 0.5)

    def stamp(t):
        for i, (k, st) in enumerate(docs):
            u = t - i * 7
            st.scale = (1, 1, 1) if u >= 0 and t < N - 2 else (0, 0, 0)
            k.location.z = 0.12 if 0 <= u < 2 else 0
        for i, pair in enumerate(fl):
            for o in pair:
                o.location.y = 0.05 * (i / 3) * wave(t, 2, -i * 0.14)

    ANIM.append(stamp)


def email():
    cyl(0, 0, 0, 0.09, 0.09, 1.1, "8c6664", 8)
    boxes([(-0.45, -0.8, 1.1, 0.9, 1.6, 0.55)], "a8474a")
    o = cyl(0, 0.8, 1.65, 0.45, 0.45, 1.6, "a8474a", 18)
    o.rotation_euler.x = PI / 2
    o = cyl(0, -0.78, 1.65, 0.36, 0.36, 0.04, "1f2a36", 18)
    o.rotation_euler.x = PI / 2
    boxes([(-0.36, -0.82, 1.16, 0.72, 0.03, 0.5)], "1f2a36")
    fl = empty(-0.47, 0.35, 1.55)
    boxes([(-0.04, -0.04, 0, 0.05, 0.08, 0.75), (-0.04, -0.04, 0.5, 0.05, 0.4, 0.25)], "ecc09a", fl)
    k = empty(0, -1.0, 1.4)
    boxes([(-0.3, -0.6, -0.02, 0.6, 0.9, 0.05)], "fbfbf4", k)
    boxes([(-0.06, -0.24, 0.03, 0.12, 0.16, 0.01)], "c9665f", k)
    for i in range(9):
        a = i * 0.7
        ball(0.5 * math.cos(a), 0.45 * math.sin(a), 0.1, 0.18 + (i % 3) * 0.05, ("477f64", "65a07a")[i % 2], 1)

    def post(t):
        k.location.y = -0.75 - 0.35 * (0.5 + 0.5 * wave(t, 1))
        fl.rotation_euler.x = -0.15 + 0.15 * wave(t, 2)

    ANIM.append(post)


def instagram():
    c = empty(0, 0, 0.12, -PI / 4 + 0.45)
    boxes([(-1.15, -0.4, 0, 2.3, 0.8, 1.35)], "eef2ec", c)
    boxes([(-1.16, -0.41, 0.25, 2.32, 0.82, 0.62)], "2c3b4a", c)
    boxes([(-0.45, -0.3, 1.35, 0.9, 0.6, 0.25)], "d6dfdb", c)
    fl = boxes([(-0.3, -0.33, 1.4, 0.6, 0.04, 0.16)], "a9d0d6", c)
    for r, d, m in ((0.56, 0.3, "667d8b"), (0.46, 0.42, "1f2a36"), (0.33, 0.45, "2f769f")):
        o = cyl(0, -0.4, 0.62, r, r, d, m, 20, c)
        o.rotation_euler.x = PI / 2
    ball(-0.12, -0.84, 0.76, 0.08, "fbfbf4", 1, parent=c)
    b = cyl(0.8, 0, 1.35, 0.16, 0.16, 0.12, "c9665f", 10, c)
    boxes([(-0.95, -0.42, 1.02, 0.3, 0.04, 0.18)], "c9665f", c)
    ph = boxes([(-0.55, -0.35, 0, 1.1, 0.7, 0.03)], "fbfbf4", None)
    pic = boxes([(-0.45, -0.18, 0.03, 0.9, 0.46, 0.01)], "5ba4a8", None)
    hill = boxes([(-0.45, -0.18, 0.04, 0.5, 0.2, 0.01), (0.1, -0.18, 0.04, 0.35, 0.28, 0.01)], "33614f", None)

    def snap_(t):
        b.scale.z = 0.4 if 3 <= t < 6 else 1
        fl.scale = (1.35, 1.6, 1.5) if 4 <= t < 7 else (1, 1, 1)
        c.location.z = 0.12 + (0.06 if 3 <= t < 6 else 0)
        u = max(0, min(1, (t - 7) / 6))
        for o in (ph, pic, hill):
            o.location = (-1.0 - 0.45 * u, -1.0 - 0.35 * u, 0.01)
            o.rotation_euler.z = -0.4 * u
            o.scale = (u, u, 1) if u else (0, 0, 0)

    ANIM.append(snap_)


def facebook():
    a = folk(-0.75, 0.35, 0, "245a80", rot=TOWARD - 0.5, s=1.45)
    b = folk(0.75, -0.55, 0, "ecc09a", rot=TOWARD + 0.5, s=1.45)
    chat(a)
    chat(b, 0.5)
    bub = []
    for (x, y), c, ink in (((-0.75, 0.35), "fbfbf4", "667d8b"), ((0.75, -0.55), "2f769f", "fbfbf4")):
        k = empty(x, y, 1.85, -PI / 4)
        boxes([(-0.55, -0.05, 0.18, 1.1, 0.1, 0.62), (-0.1, -0.05, 0.05, 0.2, 0.1, 0.16)], c, k)
        d = [boxes([(-0.33 + i * 0.25, -0.08, 0.42, 0.15, 0.04, 0.15)], ink, k) for i in range(3)]
        bub.append((k, d))

    def bubbles(t):
        for n, (k, d) in enumerate(bub):
            u = (t + n * N // 2) % N
            s = 0 if u >= 20 else min(1.0, (u + 1) / 3)
            k.scale = (s, s, s)
            for i, o in enumerate(d):
                o.location.z = 0.07 if (u // 2) % 3 == i else 0

    ANIM.append(bubbles)


def whoami():
    """Zneb's own avatar, every pixel given depth."""
    rows = json.load(open(os.path.join(HERE, "avatar.json")))
    H, W, u = len(rows), len(rows[0]), 0.1
    solid = [[bool(c) for c in r] for r in rows]

    def dist(j, i, cap=9):  # steps to the nearest empty pixel, so the edges round off
        for d in range(1, cap):
            for a in range(-d, d + 1):
                b = int((d * d - a * a) ** 0.5)
                for y, x in ((j + a, i + b), (j + a, i - b)):
                    if y < H and (y < 0 or not (0 <= x < W) or not solid[y][x]):
                        return d
        return cap

    e = empty()
    parts, opened, shut = {}, {}, {}
    hair = ("241f29", "3d2f38", "5b4349")
    for j in range(H):
        for i in range(W):
            c = rows[j][i]
            if not c:
                continue
            k = dist(j, i)
            d = 9 * (1 - (1 - k / 9) ** 2) ** 0.5 + 1
            if c in ("f0c4a0", "d99b7c", "d98a78") or 24 < j < 47 and c not in hair:
                d = min(d, 6.5)  # keep the face flat
            if j >= 47 and c not in ("f0c4a0", "d99b7c"):
                d *= 0.8
            elif c in hair and j < 34:
                d += 2 + (0.9 if c == "5b4349" else 0)
            cube = ((i - W / 2) * u, -d * u, (H - j) * u, u, 2 * d * u, u)
            if 30 <= j <= 36 and (31 <= i <= 38 or 48 <= i <= 54):  # eyes open and shut swap places
                opened.setdefault(c, []).append(cube)
                shut.setdefault("3d2f38" if j == 34 else "f0c4a0", []).append(cube)
            else:
                parts.setdefault(c, []).append(cube)
    for c, l in parts.items():
        o = boxes(l, c, e)
        o.color = (hash(c) % 97 / 97, hash(c) % 89 / 89, hash(c) % 83 / 83, 1)
    opened = [boxes(l, c, e) for c, l in opened.items()]
    shut = [boxes(l, c, e) for c, l in shut.items()]

    def look(t):
        e.rotation_euler.z = math.radians(-6 + 13 * math.sin(math.tau * t / N))
        e.location.z = -0.04 * (0.5 + 0.5 * math.sin(math.tau * t / N * 2))
        blink = t in (20, 21, 50, 51, 54, 55)
        for o in opened + shut:
            o.scale = (1, 1, 1) if (o in shut) == blink else (0, 0, 0)

    ANIM.append(look)


def stack(widths, rows=1):
    """The jeepney from the side. The names are painted on afterwards, in the empty panels."""
    bays, L = len(widths), sum(widths)
    at = [sum(widths[:i]) for i in range(bays + 1)]
    x0 = -(L + 2.07) / 2
    e = empty(x0, 0, 0)
    lift = 0.62 * (rows - 1)
    top = 2.95 + lift
    body = [
        (-0.15, 0.55),
        (-0.15, top - 0.1),
        (0.05, top),
        (L + 0.1, top),
        (L + 0.45, 1.75 + lift * 0.5),
        (L + 2.05, 1.5 + lift * 0.4),
        (L + 2.25, 1.2),
        (L + 2.25, 0.55),
    ]
    n, w = len(body), 0.9
    mesh(
        "jb",
        [(a, -w, b) for a, b in body] + [(a, w, b) for a, b in body],
        [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)],
        "eef2ec",
        e,
    )
    wz = 1.95 + lift
    for i in range(bays):
        x, bw = at[i], widths[i]
        boxes([(x + 0.1, -w - 0.01, wz, bw - 0.2, 0.012, 0.75)], "2c3b4a", e)
        if i % 5 != 3:  # someone in most windows
            h = empty(x + bw / 2 + (0.12 if i % 2 else -0.12), -w - 0.03, wz, parent=e)
            shirt = ("c9665f", "5ba4a8", "ecc09a", "7db4c8", "8fbd92")[i % 5]
            boxes([(-0.24, 0, 0, 0.48, 0.02, 0.2)], shirt, h)
            ball(0, 0, 0.36, 0.18, "c79a86", 2, (1, 0.1, 1), h)
            ball(-0.03, -0.012, 0.46, 0.185, "2d2a33", 2, (1, 0.1, 0.6), h)
            boxes([(0.0, -0.04, 0.29, 0.035, 0.01, 0.06), (0.1, -0.04, 0.29, 0.035, 0.01, 0.06)], "1f2a36", h)
            ANIM.append(lambda t, h=h, i=i: setattr(h.location, "z", wz + 0.035 * wave(t, 2, i * 0.27)))
        for r in range(rows):
            c = ("245a80", "a8474a", "33614f", "3a8790")[(i + r * 2) % 4]
            boxes([(x + 0.05, -w - 0.012, 1.22 + r * 0.62, bw - 0.1, 0.014, 0.54)], c, e)
    for z, c in ((0.98, "d98f6c"), (0.84, "3a8790")):
        boxes([(-0.15, -w - 0.015, z, L + 2.4, 0.015, 0.1)], c, e)
    boxes([(-0.25, -w - 0.12, top, L + 0.75, 2 * w + 0.24, 0.1)], "d98f6c", e)
    boxes(
        [(-0.1, -w, top + 0.3, L + 0.2, 0.05, 0.05)] + [(at[i] - 0.05, -w, top + 0.1, 0.05, 0.05, 0.22) for i in range(bays + 1)],
        "9fb1b5",
        e,
    )
    q = random.Random(3)
    x = 0.2
    while x < L - 1:
        a, b, c = q.uniform(0.5, 1.1), q.uniform(0.3, 0.62), q.choice(["ab8580", "477f64", "245a80", "c9aca2", "5ba4a8", "93857a"])
        boxes([(x, -0.5, top + 0.1, a, 0.8, b)], c, e)
        boxes([(x + a * 0.45, -0.52, top + 0.1, 0.06, 0.84, b + 0.02)], "2c3b4a", e)
        x += a + q.uniform(0.08, 0.7)
    boxes([(L + 0.02, -w - 0.012, wz - lift * 0.0, 0.2, 0.012, 0.6)], "7db4c8", e)
    boxes([(L + 0.75, -w - 0.012, 1.18, 0.95, 0.012, 0.06), (L + 0.75, -w - 0.012, 1.3, 0.95, 0.012, 0.06)], "9fb1b5", e)
    boxes([(L + 2.2, -w - 0.05, 0.55, 0.22, 2 * w + 0.1, 0.16), (-0.35, -w - 0.05, 0.55, 0.22, 2 * w + 0.1, 0.16)], "82979f", e)
    ball(L + 2.2, -0.6, 1.05, 0.16, "fbfbf4", 2, parent=e)
    boxes(
        [
            (L + 1.55, -0.1, 1.55 + lift * 0.4, 0.4, 0.12, 0.12),
            (L + 1.85, -0.1, 1.6 + lift * 0.4, 0.12, 0.12, 0.3),
            (L + 1.9, -0.1, 1.82 + lift * 0.4, 0.22, 0.12, 0.12),
        ],
        "9fb1b5",
        e,
    )  # the little horse
    spokes = []
    for wx in (1.35, L + 1.25):
        arch = cyl(wx, -w - 0.005, 0.5, 0.66, 0.66, 0.02, "2c3b4a", 22, e)
        arch.rotation_euler.x = PI / 2
        k = empty(wx, -w - 0.03, 0.5, parent=e)
        for r, d, m in ((0.52, 0.06, "1f2a36"), (0.3, 0.09, "d6dfdb"), (0.1, 0.12, "d98f6c")):
            o = cyl(0, 0, 0, r, r, d, m, 20, k)
            o.rotation_euler.x = PI / 2
        boxes([(-0.27, -0.105, -0.03, 0.54, 0.02, 0.06), (-0.03, -0.105, -0.27, 0.06, 0.02, 0.54)], "667d8b", k)
        spokes.append(k)
    box(-30, -40, -0.05, 60, 41.6, 0.06, "4e6373")
    box(-30, 1.6, -0.05, 60, 1.2, 0.2, "d6dfdb")
    P_ = 320 / PPU
    far = empty()
    for m in range(-4, 5):
        d = empty(m * P_, 0, 0, parent=far)
        for i in range(4):
            boxes([(i * P_ / 4, -1.7, 0.012, P_ / 9, 0.16, 0.01)], "fbfbf4", d)
        boxes(
            [(i * P_ / 10, 2.7, 0.15, 0.1, 0.1, 0.75) for i in range(10)] + [(0, 2.7, 0.88, P_, 0.1, 0.1), (0, 2.72, 0.5, P_, 0.06, 0.06)],
            "eef2ec",
            d,
        )
        for x, h in ((P_ * 0.18, 3.3), (P_ * 0.72, 2.7)):
            before = set(S.collection.objects)
            palm(x, 2.2, 0.15, h)
            for o in set(S.collection.objects) - before:
                if not o.parent:
                    o.parent = d
        cyl(P_ * 0.46, 2.3, 0.15, 0.05, 0.04, 3.9, "33614f", 6, d)
        cyl(P_ * 0.46, 2.3, 4.05, 0.14, 0.2, 0.32, "fbfbf4", 7, d)

    def roll(t):
        far.location.x = -P_ * t / N
        e.location.z = 0.045 * (t % 2) + 0.02 * wave(t, 3)
        for k in spokes:
            k.rotation_euler.y = PI / 2 * t / 5

    ANIM.append(roll)


# scene, centre, then (width, height, units across, how far below the middle it sits) for desktop and phone
VIEW = {
    "claynotes": (claynotes, (-0.1, -0.1), (640, 460, 6.9, 26), (640, 380, 7.6, 10)),
    "cafe-nahum": (cafe, (0, 0), (640, 460, 8.6, 58), (640, 400, 9.6, 48)),
    "shuttlesense": (shuttlesense, (0, 0), (630, 340, 8.9, 30), (310, 230, 7.4, 16)),
    "resq": (resq, (0.2, -0.2), (630, 340, 9.4, 56), (310, 230, 7.6, 32)),
    "lugarithm": (lugarithm, (0, 0.2), (630, 340, 12.0, 66), (310, 230, 9.6, 32)),
    "procurechain": (procurechain, (0, -0.1), (630, 340, 11.8, 74), (310, 230, 8.4, 40)),
    "email": (email, (0.1, -0.3), (414, 270, 5.0, 86), (204, 180, 3.9, 52)),
    "instagram": (instagram, (-0.2, -0.2), (414, 270, 5.0, 50), (204, 180, 4.0, 30)),
    "facebook": (facebook, (0, -0.1), (414, 270, 5.0, 84), (204, 180, 4.0, 48)),
}


def frame(kind, w, h, span, centre, drop):
    global RX, RY
    RX, RY = w, h
    S.render.resolution_x, S.render.resolution_y = w, h
    cam = S.camera
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.ortho_scale = span
    pitch, yaw = {"side": (82, 0), "bust": (84, -14), "iso": (60, -45)}[kind]
    cam.rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
    cam.location = Vector((*centre, 0)) + cam.rotation_euler.to_matrix() @ Vector((0, 0, 90))
    cam.data.shift_y = drop / w
    if kind == "bust":
        cam.location.z += 3.62


name = args[0]
if name == "whoami":
    N = 60
frames = [int(a) for a in args[1:]] or list(range(N))
camera(0, 0)
light()
setup()
base = OUT
if name.startswith("stack"):
    wide = name == "stack"
    PPU = 40 if wide else 34
    stack([w / PPU for w in ((52, 46, 74, 74, 54, 54, 46, 46) if wide else (74, 54, 46, 46))], 1 if wide else 2)
    views = [("desk", "side", 1280, 380, 640 / 40, (0, 0), 128)] if wide else [("phone", "side", 640, 400, 320 / 34, (0, 0), 132)]
elif name == "whoami":
    whoami()
    views = [("desk", "bust", 520, 500, 7.6, (0, 0), 0)]
else:
    make, centre, *sizes = VIEW[name]
    make()
    views = [(size, "iso", w, h, span, centre, drop) for size, (w, h, span, drop) in zip(("desk", "phone"), sizes)]
floor = box(-80, -80, -0.02, 160, 160, 0.02, "9fb1b5")
floor.color = (1, 1, 1, 1)
if name == "whoami":  # no floor: a plain backdrop far behind, facing the camera
    floor.location = (-80, 30, -80)
    floor.scale = (1, 0.001, 8000)
    sun = bpy.data.objects["sun"]
    sun.rotation_euler = (math.radians(76), 0, math.radians(-34))
    sun.data.energy = 1.75
    sun.data.angle = 0.3
if name.startswith("stack"):
    bpy.data.objects["sun"].rotation_euler = (math.radians(52), 0, math.radians(-30))
    bpy.data.objects["sun"].data.energy = 2.6
for size, kind, w, h, span, centre, drop in views:
    frame(kind, w, h, span, centre, drop)
    OUT = os.path.join(base, f"{name}-{size}")
    os.makedirs(OUT, exist_ok=True)
    for t in frames:
        shoot(t)
print("done", name, len(S.objects))
