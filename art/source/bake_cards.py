"""Set the lettering on the rendered scenes and save the page's fixed panels to assets/page.

python art/source/bake_cards.py [name ...] [--still FOLDER]
"""

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
from bake import PL, P, convert, iso_text  # noqa: E402
from panels import HEAD, INDEX, blank, prompt, rect, text, width, wrap  # noqa: E402
from render_profile import PAGE, save_gif  # noqa: E402

INK, PAPER = "1f2a36", "fbfbf4"
# field, shadow on it, title, body, quiet
SKY = ("a9d0d6", "7db4c8", INK, INK, "3b4d5e")
CARDS = {
    "claynotes": (
        ("7db4c8", "4c93b4", INK, INK, "1c3f5c"),
        "Claynotes",
        "Turns your own files into notes, quizzes and flashcards.",
        "My project",
    ),
    "cafe-nahum": (
        ("ecc09a", "d98f6c", INK, INK, "6e4e54"),
        "Café Nahum POS",
        "A register for one tablet, bad internet and handwritten receipts.",
        "My project",
    ),
    "shuttlesense": (
        ("1d4f55", "24473f", PAPER, "d6dfdb", "8cc3c2"),
        "ShuttleSense",
        "Watches badminton videos and tells players what to fix.",
        "Made with friends",
    ),
    "resq": (("d6dfdb", "9fb1b5", "7b3338", INK, "4e6373"), "ResQ", "Report an emergency by tapping icons.", "Made with friends"),
    "lugarithm": (
        ("8fbd92", "65a07a", INK, INK, "24473f"),
        "Lugarithm",
        "A jeepney road trip that teaches you to code.",
        "Made with friends",
    ),
    "procurechain": (
        ("245a80", "1c3f5c", PAPER, "d6dfdb", "a9d0d6"),
        "ProcureChain",
        "Tracks town budgets and flags tampered documents.",
        "Made with friends",
    ),
}
LINKS = {
    "email": (("5ba4a8", "3a8790", INK, INK, INK), "Email", "Say hello"),
    "instagram": (("c9aca2", "ab8580", INK, INK, INK), "Instagram", "@nebnebz"),
    "facebook": (("bcd6ae", "8fbd92", INK, INK, INK), "Facebook", "zneb.delariman"),
}
PLATES = {
    "desk": ("HTML", "CSS", "JavaScript", "TypeScript", "Python", "NumPy", "Java", "C++"),
    "phone": ("JavaScript", "Python", "HTML", "CSS", "TypeScript", "NumPy", "Java", "C++"),
}


HEADROOM = {"desk": 50, "phone": 4}


def scene(folder, t, field, shadow):
    """The render as palette indexes, with its bare floor replaced by one flat colour and one flat shadow."""
    c, i = (HERE / "r" / folder / f"{k}{t:02d}.png" for k in "ci")
    q = convert(c, i).astype(np.uint8)
    ids = np.asarray(Image.open(i).convert("RGB")).astype(int)
    light = np.asarray(Image.open(c).convert("RGB")).astype(int).sum(2)
    floor = (ids > 250).all(2)
    level = np.percentile(light[floor], 80) if floor.any() else 0
    q[floor] = INDEX[field]
    q[floor & (light < level * 0.72)] = INDEX[shadow]
    return q, ids, floor


def card(name, size, t):
    (field, shadow, title, body, quiet), label, line, who = CARDS[name]
    q, ids, _ = scene(f"{name}-{size}", t, field, shadow)
    if name in ("resq", "lugarithm"):
        for key, (x, y, col, down) in json.loads((HERE / "r" / f"{name}-{size}" / f"s{t:02d}.json").read_text()).items():
            iso_text(q, ids, key, x, y, np.array(col), "a8474a" if key == "RESQ" else INK, down)
    q = np.vstack([blank(q.shape[1], HEADROOM[size], field), q])
    H, W = q.shape
    m = 9 if size == "phone" else 18
    face = ("Jersey20", 20) if size == "phone" else HEAD
    text(q, m, m, label, title, face)
    y = m + (22 if size == "phone" else 31)
    for part in wrap(line, W - 2 * m + 2):
        text(q, m, y, part, body)
        y += 14
    if size == "desk":
        text(q, W - m, m + 8, who, quiet, align="right")
    return q


def link(name, size, t):
    (field, shadow, title, body, _), label, line = LINKS[name]
    q, _, _ = scene(f"{name}-{size}", t, field, shadow)
    q = np.vstack([blank(q.shape[1], 46 if size == "desk" else 34, field), q])
    H, W = q.shape
    m = 8 if size == "phone" else 16
    if size == "phone":
        text(q, W / 2, m + 1, label, title, ("Jersey20", 20), "center")
        text(q, W / 2, m + 20, line, body, align="center")
    else:
        text(q, m, m, label, title, HEAD)
        text(q, m, m + 29, line, body)
    return q


def whoami(size, t):
    field, shadow, ink, body, quiet = SKY
    q, _, floor = scene("whoami-desk", t, field, shadow)
    q[floor] = INDEX[field]
    roles = (("Full-stack web", "245a80"), ("Data science", "a8474a"), ("Machine learning", "33614f"))
    line = "I study computer science at West Visayas State University. I build useful software, explore data and learn in public."
    if size == "desk":
        frame = blank(640, 262, field)
        frame[12:, 14:274] = q
        x, y = 290, 34
        prompt(frame, x, y, "./whoami.sh", ink, quiet, t)
        text(frame, x - 1, y + 26, "Zneb Delariman", ink, ("Jersey15", 54))
        y += 82
        for part in wrap(line, 326):
            text(frame, x, y, part, body)
            y += 15
        y += 12
        for label, color in roles:
            w = width(label) + 14
            rect(frame, x, y, w, 21, color)
            text(frame, x + 7, y + 6, label, PAPER)
            x += w + 5
        return frame
    frame = blank(320, 384, field)
    frame[384 - 250 :, 74:320] = q[:, :246]
    prompt(frame, 14, 16, "./whoami.sh", ink, quiet, t)
    text(frame, 13, 39, "Zneb Delariman", ink, ("Jersey15", 43))
    y = 76
    for part in wrap(line, 294):
        text(frame, 14, y, part, body)
        y += 15
    y = 384 - 3 * 26 - 8
    for label, color in roles:
        w = width(label) + 14
        rect(frame, 14, y, w, 21, color)
        text(frame, 21, y + 6, label, PAPER)
        y += 26
    return frame


def projects(size, t):
    W = 640 if size == "desk" else 320
    frame = blank(W, 44 if size == "desk" else 40, INK)
    m = 24 if size == "desk" else 14
    prompt(frame, m, 17 if size == "desk" else 15, "ls projects/", PAPER, "9fb1b5", t)
    if size == "desk":
        text(frame, W - m, 17, "Click a picture to open the project", "9fb1b5", align="right")
    return frame


def stack(size, t):
    folder = "stack-desk" if size == "desk" else "stack-phone-phone"
    q, _, _ = scene(folder, t, "8cc3c2", "5ba4a8")
    H, W = q.shape
    ppu = 40 if size == "desk" else 34
    widths = (52, 46, 74, 74, 54, 54, 46, 46) if size == "desk" else (74, 54, 46, 46)
    rows = 1 if size == "desk" else 2
    left = W / 2 - (sum(widths) + 2.07 * ppu) / 2
    # the words bounce with the body (see roll() in cards.py)
    bounce = 0.045 * (t % 2) + 0.02 * math.sin(math.tau * t / 24 * 3)
    first = STACK_TOP[size] - round(bounce * ppu)
    for n, word in enumerate(PLATES[size]):
        r, i = divmod(n, len(widths))
        x = left + sum(widths[:i]) + widths[i] / 2
        text(q, x, first + r * round(0.62 * ppu), word, PAPER, align="center")
    head = blank(W, 40, "8cc3c2")
    prompt(head, 24 if size == "desk" else 14, 20, "stack --list", INK, "1d4f55", t)
    return np.vstack([head, q])


STACK_TOP = {"desk": 101, "phone": 94}


def make(job):
    name, size, t = job
    if name in CARDS:
        return card(name, size, t)
    if name in LINKS:
        return link(name, size, t)
    return {"whoami": whoami, "projects": projects, "stack": stack}[name](size, t)


def steady(frames, tolerance=0.13):
    """Still pixels should not shimmer: snap small wobbles to each pixel's usual colour."""
    q = np.stack(frames)
    count = np.stack([(q == k).sum(0) for k in range(len(PL))])
    usual = count.argmax(0).astype(np.uint8)
    gap = np.sqrt(((PL[:, None] - PL[None]) ** 2).sum(2))
    share = count.max(0) >= len(frames) * 0.6
    return list(np.where(share & (gap[q, usual[None]] < tolerance), usual[None], q))


if __name__ == "__main__":
    args = sys.argv[1:]
    still = args[args.index("--still") + 1] if "--still" in args else None
    names = [a for a in args if a in CARDS or a in LINKS or a in ("whoami", "projects", "stack")] or [
        *CARDS,
        *LINKS,
        "whoami",
        "projects",
        "stack",
    ]
    palette = [[int(v) for v in c] for c in P]
    PAGE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        for name in names:
            for size in ("desk", "phone"):
                if still:
                    Image.fromarray(P[make((name, size, 8))].astype(np.uint8)).save(Path(still) / f"{name}-{size}.png")
                    continue
                count = 48 if name == "whoami" else 24
                frames = steady(list(pool.map(make, [(name, size, t) for t in range(count)])))
                h, w = frames[0].shape
                out = PAGE / (f"{name}.gif" if size == "desk" else f"{name}-phone.gif")
                save_gif(frames, palette, (0, 0, w, h), out)
                print(out.name, out.stat().st_size // 1024, "KB")
