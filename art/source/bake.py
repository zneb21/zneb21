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
from panels import GLYPHS, SCENE, WALL, WATER, save_gif  # noqa: E402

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
INK = {
    "CAFE NAHUM": "fbfbf4",
    "SHUTTLESENSE": "245a80",
    "LUGARITHM": "1f2a36",
    "RESQ": "a8474a",
    "CLAYNOTES": "fbfbf4",
    "PROCURECHAIN": "245a80",
    "NEXT PROJECT": "1f2a36",
    "COMING SOON": "ecc09a",
}


def iso_text(q, ids, s, x, y, col, ink, down=False, k=1):
    """Lettering that follows a wall: two pixels along, one pixel up (or down). Only lands on that wall."""
    x0 = x
    for ch in s:
        for j, row in enumerate(GLYPHS[ch]):
            for i, b in enumerate(row):
                if b == "1":
                    for a in range(k):
                        for c in range(k):
                            xx = x + i * k + a
                            yy = y + j * k + c + (((xx if k > 1 else x) - x0) // 2) * (1 if down else -1)
                            if 0 <= xx < q.shape[1] and 0 <= yy < q.shape[0] and (abs(ids[yy, xx] - col) < 12).all():
                                q[yy, xx] = I[ink]
        x += (len(GLYPHS[ch][0]) + 1) * k
    return x


FRAMES = 60
RIPPLE_ID = (224, 160, 240)  # these are set in city.py
WATER_ID, WALL_ID = (160, 224, 16), (0, 255, 0)


def one(t):
    q = convert(HERE / f"r/c{t:02d}.png", HERE / f"r/i{t:02d}.png")
    ids = np.asarray(Image.open(HERE / f"r/i{t:02d}.png").convert("RGB")).astype(int)
    for key, (x, y, col, down, scale) in json.loads((HERE / f"r/s{t:02d}.json").read_text()).items():
        word = key.rstrip("0123456789")
        if word in INK and down is not None:
            iso_text(q, ids, word, x, y, np.array(col), INK[word], down, scale)
    disc = abs(ids - np.array(RIPPLE_ID)).sum(2) < 5  # hollow out the discs under the fish, so they read as rings
    inner = disc.copy()
    for step in ((3, 0), (-3, 0), (0, 5), (0, -5)):
        inner &= shift(disc, *step)
    q[inner] = I["4c93b4"]
    zone = np.zeros(q.shape, np.uint8)
    zone[abs(ids - np.array(WATER_ID)).sum(2) < 4] = WATER
    zone[abs(ids - np.array(WALL_ID)).sum(2) < 4] = WALL
    return q.astype(np.uint8), zone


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
        frames, zones = zip(*pool.map(one, range(FRAMES)))
    # The base the refresh paints on: water and wall pixels carry a marker on top of their colour.
    out = ART / "street.gif"
    save_gif([frame + zone for frame, zone in zip(steady(frames), zones)], out, still=False)
    print(out.name, out.stat().st_size // 1024, "KB")
