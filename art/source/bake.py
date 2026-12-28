"""Turn the Blender frames of the street into pixel art.

blender -b -P art/source/city.py -- all 0 60
python art/source/bake.py
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(ART.parent / "scripts"))
from panels import SCENE, rounded, save_gif  # noqa: E402

PAL = SCENE
P = np.array([[int(h[i : i + 2], 16) for i in (0, 2, 4)] for h in PAL], float)


def lab(c):
    c = c / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    l = np.cbrt(c @ np.array([[0.4122, 0.2119, 0.0883], [0.5363, 0.6807, 0.2817], [0.0514, 0.1074, 0.6300]]))
    return l @ np.array([[0.2105, 1.978, 0.0259], [0.7936, -2.4286, 0.7828], [-0.0041, 0.4506, -0.8087]])


PL = lab(P)


def snap(a):
    """The nearest palette colour for every pixel, worked out once per distinct colour."""
    flat = np.clip(np.rint(a.reshape(-1, 3)), 0, 255).astype(np.int64)
    keys, inverse = np.unique((flat[:, 0] << 16) + (flat[:, 1] << 8) + flat[:, 2], return_inverse=True)
    L = lab(np.stack([keys >> 16, (keys >> 8) & 255, keys & 255], 1).astype(float))
    L[:, 0] = np.clip((L[:, 0] - 0.5) * 1.16 + 0.485, 0, 1)
    W = np.array([1, 1.35, 1.35])
    out = np.empty(len(L), int)
    for i in range(0, len(L), 20000):
        out[i : i + 20000] = (((L[i : i + 20000, None] - PL[None]) * W) ** 2).sum(2).argmin(1)
    return out[inverse].reshape(a.shape[:-1])


def shift(a, dy, dx):
    return np.roll(a, (dy, dx), (0, 1))


def soften(a, ids, reach=2, tones=26):
    """Average the grain away inside each object, without crossing its edge or a shadow's edge."""
    a = a.astype(np.float32)
    total, weight, light = a.copy(), np.ones(ids.shape, np.float32), a.mean(2)
    H, W = ids.shape
    for dy in range(reach + 1):
        for dx in range(-reach, reach + 1):
            if (dy, dx) <= (0, 0):
                continue  # each pair of pixels is compared once and counted both ways
            here = (slice(0, H - dy), slice(max(0, -dx), W - max(0, dx)))
            there = (slice(dy, H), slice(max(0, dx), W - max(0, -dx)))
            near = (ids[here] == ids[there]) & (abs(light[here] - light[there]) < tones)
            weight[here] += near
            weight[there] += near
            mask = near[..., None]
            total[here] += a[there] * mask
            total[there] += a[here] * mask
    return total / weight[..., None]


def despeckle(q, ids, rounds=3):
    """Repaint pixels that have almost no neighbour of their own colour in the same object."""
    steps = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
    H, W = q.shape
    for _ in range(rounds):
        kin = np.zeros(q.shape, np.int8)
        for step in steps:
            kin += (shift(q, *step) == q) & (shift(ids, *step) == ids)
        ys, xs = np.nonzero(kin <= 2)
        near = np.stack(
            [np.where(ids[(ys - dy) % H, (xs - dx) % W] == ids[ys, xs], q[(ys - dy) % H, (xs - dx) % W], -1) for dy, dx in steps]
        )
        votes = (near[:, None] == near[None]).sum(0) * (near >= 0)
        best = votes.argmax(0)
        pick = np.arange(len(ys))
        change = votes[best, pick] >= 4
        q = q.copy()
        q[ys[change], xs[change]] = near[best, pick][change]
    return q


def convert(c, i):
    a = np.asarray(Image.open(c).convert("RGB")).astype(float)
    d = np.asarray(Image.open(i).convert("RGB")).astype(int)
    ids = (d[..., 0] << 16) + (d[..., 1] << 8) + d[..., 2]
    a = soften(a, ids)
    down = np.zeros(ids.shape, bool)
    right = down.copy()
    down[:-1] = abs(d[1:] - d[:-1]).sum(2) > 6
    right[:, :-1] = abs(d[:, 1:] - d[:, :-1]).sum(2) > 6
    # a line only where the two sides also differ in tone, so flat joints stay clean
    g = a.mean(2)
    td = np.zeros_like(g)
    td[:-1] = abs(g[1:] - g[:-1])
    tr = np.zeros_like(g)
    tr[:, :-1] = abs(g[:, 1:] - g[:, :-1])
    e = (down & (td > 16)) | (right & (tr > 16))
    q = despeckle(snap(a), ids)
    a[e] *= 0.74
    q[e] = snap(a[e][None])[0]
    return q


I = {h: i for i, h in enumerate(PAL)}
F = {
    c: r.split()
    for c, r in {
        "A": "010 101 111 101 101",
        "B": "110 101 110 101 110",
        "C": "011 100 100 100 011",
        "D": "110 101 101 101 110",
        "E": "111 100 110 100 111",
        "F": "111 100 110 100 100",
        "G": "011 100 101 101 011",
        "H": "101 101 111 101 101",
        "I": "1 1 1 1 1",
        "J": "001 001 001 101 010",
        "K": "101 101 110 101 101",
        "L": "100 100 100 100 111",
        "M": "10001 11011 10101 10001 10001",
        "N": "1001 1101 1011 1001 1001",
        "O": "010 101 101 101 010",
        "P": "110 101 110 100 100",
        "Q": "010 101 101 111 011",
        "R": "110 101 110 101 101",
        "S": "011 100 010 001 110",
        "T": "111 010 010 010 010",
        "U": "101 101 101 101 111",
        "V": "101 101 101 101 010",
        "W": "10001 10001 10101 11011 10001",
        "Y": "101 101 010 010 010",
        "X": "101 101 010 101 101",
        "Z": "111 001 010 100 111",
        "0": "111 101 101 101 111",
        "1": "01 11 01 01 01",
        "2": "110 001 010 100 111",
        "3": "110 001 010 001 110",
        "4": "101 101 111 001 001",
        "5": "111 100 110 001 110",
        "6": "111 100 111 101 111",
        "7": "111 001 010 010 010",
        "8": "111 101 111 101 111",
        "9": "111 101 111 001 111",
        ",": "0 0 0 1 1",
        " ": "00 00 00 00 00",
    }.items()
}
INK = {"CAFE NAHUM": "fbfbf4", "SHUTTLESENSE": "245a80", "LUGARITHM": "1f2a36", "RESQ": "a8474a", "CLAYNOTES": "fbfbf4"}


def iso_text(q, ids, s, x, y, col, ink, down=False, k=1):
    """Lettering that follows a wall: two pixels along, one pixel up (or down). Only lands on that wall."""
    x0 = x
    for ch in s:
        for j, row in enumerate(F[ch]):
            for i, b in enumerate(row):
                if b == "1":
                    for a in range(k):
                        for c in range(k):
                            xx = x + i * k + a
                            yy = y + j * k + c + (((xx if k > 1 else x) - x0) // 2) * (1 if down else -1)
                            if 0 <= xx < q.shape[1] and 0 <= yy < q.shape[0] and (abs(ids[yy, xx] - col) < 12).all():
                                q[yy, xx] = I[ink]
        x += (len(F[ch][0]) + 1) * k
    return x


FRAMES = 60
RIPPLES = ((160, 102, 234), (227, 234, 126), (194, 239, 92), (200, 232, 254))  # their colours in the ID pass
CROP = {"street": (0, 0, 1280, 1060), "street-phone": (300, 40, 1260, 1040)}


def one(t):
    q = convert(HERE / f"r/c{t:02d}.png", HERE / f"r/i{t:02d}.png")
    ids = np.asarray(Image.open(HERE / f"r/i{t:02d}.png").convert("RGB")).astype(int)
    for key, (x, y, col, down) in json.loads((HERE / f"r/s{t:02d}.json").read_text()).items():
        word = key.rstrip("0123456789")
        if word in INK and down is not None:
            iso_text(q, ids, word, x, y, np.array(col), INK[word], down, 2)
    for ripple in RIPPLES:  # hollow out the discs under the fish, so they read as rings
        disc = abs(ids - np.array(ripple)).sum(2) < 4
        inner = disc.copy()
        for step in ((3, 0), (-3, 0), (0, 5), (0, -5)):
            inner &= shift(disc, *step)
        q[inner] = I["4c93b4"]
    return q.astype(np.uint8)


def steady(frames, tolerance=0.13):
    """Still pixels should not shimmer: snap small wobbles to each pixel's usual colour."""
    q = np.stack(frames)
    most, usual = np.zeros(q.shape[1:], np.uint8), np.zeros(q.shape[1:], np.uint8)
    for k in np.unique(q):
        count = (q == k).sum(0).astype(np.uint8)
        more = count > most
        most[more], usual[more] = count[more], k
    gap = np.eye(256, dtype=bool)  # brand colours and see-through pixels only match themselves
    gap[: len(PL), : len(PL)] = np.sqrt(((PL[:, None] - PL[None]) ** 2).sum(2)) < tolerance
    settled = most >= len(q) * 0.55
    return [np.where(settled & gap[f, usual], usual, f) for f in q]


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        frames = steady(list(pool.map(one, range(FRAMES))))
    for name, (x0, y0, x1, y1) in CROP.items():
        out = ART.parent / "assets" / "page" / f"{name}.gif"
        save_gif([rounded(f[y0:y1, x0:x1].copy()) for f in frames], out)
        print(out.name, out.stat().st_size // 1024, "KB")
