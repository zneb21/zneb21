"""Turn the Blender frames into pixel art and save the parts scripts/render_profile.py needs.

blender -b -P art/source/city.py -- all 0 48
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
from render_profile import save_gif

PAL = [
    "1f2a36",
    "2c3b4a",
    "3b4d5e",
    "4e6373",
    "667d8b",
    "82979f",
    "9fb1b5",
    "bccac9",
    "d6dfdb",
    "eef2ec",
    "fbfbf4",  # ink to paper
    "1c3f5c",
    "245a80",
    "2f769f",
    "4c93b4",
    "7db4c8",
    "a9d0d6",  # arcade blue
    "1d4f55",
    "2a6a70",
    "3a8790",
    "5ba4a8",
    "8cc3c2",  # river
    "24473f",
    "33614f",
    "477f64",
    "65a07a",
    "8fbd92",
    "bcd6ae",  # leaves
    "4d3a42",
    "6e4e54",
    "8c6664",
    "ab8580",
    "c9aca2",  # brick
    "7b3338",
    "a8474a",
    "c9665f",
    "d98f6c",
    "ecc09a",
    "6b5f59",
    "93857a",
    "b8ab9c",
]
P = np.array([[int(h[i : i + 2], 16) for i in (0, 2, 4)] for h in PAL], float)


def lab(c):
    c = c / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    l = np.cbrt(c @ np.array([[0.4122, 0.2119, 0.0883], [0.5363, 0.6807, 0.2817], [0.0514, 0.1074, 0.6300]]))
    return l @ np.array([[0.2105, 1.978, 0.0259], [0.7936, -2.4286, 0.7828], [-0.0041, 0.4506, -0.8087]])


PL = lab(P)


def snap(a):
    L = lab(a.reshape(-1, 3))
    L[:, 0] = np.clip((L[:, 0] - 0.5) * 1.16 + 0.485, 0, 1)
    out = np.empty(len(L), int)
    W = np.array([1, 1.35, 1.35])
    for i in range(0, len(L), 20000):
        out[i : i + 20000] = (((L[i : i + 20000, None] - PL[None]) * W) ** 2).sum(2).argmin(1)
    return out.reshape(a.shape[:2])


def convert(c, i):
    a = np.asarray(Image.open(c).convert("RGB")).astype(float)
    d = np.asarray(Image.open(i).convert("RGB")).astype(int)
    down = np.zeros(d.shape[:2], bool)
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
    a[e] *= 0.74
    return snap(a)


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


def width(s, k=1):
    return sum(len(F[c][0]) + 1 for c in s) * k - k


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


def one(t):
    q = convert(HERE / f"r/c{t:02d}.png", HERE / f"r/i{t:02d}.png")
    ids = np.asarray(Image.open(HERE / f"r/i{t:02d}.png").convert("RGB")).astype(int)
    for k, (x, y, col, down) in json.load(open(HERE / f"r/s{t:02d}.json")).items():
        if k != "WALL" and down is not None:
            iso_text(q, ids, k, x, y, np.array(col), INK[k], down)
    return q.astype(np.uint8), (abs(ids - np.array([0, 255, 0])) < 12).all(2)


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as ex:
        R = list(ex.map(one, range(48)))
    # A pixel whose object never changes should not shimmer: snap small palette wobbles to its usual value.
    Q = np.stack([q for q, _ in R])
    n = len(PL)
    cnt = np.zeros((n,) + Q.shape[1:], np.uint8)
    for k in range(n):
        cnt[k] = (Q == k).sum(0)
    mode = cnt.argmax(0).astype(np.uint8)
    D = np.sqrt(((PL[:, None] - PL[None]) ** 2).sum(2))
    ids = np.stack([np.asarray(Image.open(HERE / f"r/i{t:02d}.png").convert("RGB")) for t in range(48)])
    same = (ids == np.median(ids[::5], 0).astype(np.uint8)).all(3)
    fix = same & (D[Q, mode[None]] < 0.13)
    print("steadied %.2f%% of pixels" % ((fix & (Q != mode)).mean() * 100))
    Q = np.where(fix, mode[None], Q)
    R = [(Q[i], R[i][1]) for i in range(48)]
    pal = [[int(v) for v in c] for c in P]
    json.dump(pal, open(ART / "palette.json", "w"))
    save_gif([q for q, _ in R], pal, (0, 0, 640, 620), ART / "street.gif", scale=1)
    Image.fromarray((np.all([m for _, m in R], 0) * 255).astype("uint8")).save(ART / "wall.png")
    d = [(R[i][0] != R[(i + 1) % 48][0]).mean() * 100 for i in range(48)]
    print("px changing per frame %%: median %.2f max %.2f loop seam %.2f" % (sorted(d)[24], max(d), d[-1]))
