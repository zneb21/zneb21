"""Set the lettering on the rendered scenes and save the page's fixed panels to assets/page.

python art/source/bake_cards.py [name ...]
"""

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bake import convert, iso_text, steady  # noqa: E402
from panels import (  # noqa: E402
    ART,
    INDEX,
    INK,
    PAPER,
    TITLE,
    blank,
    margin,
    paragraph,
    paste,
    prompt,
    rect,
    rounded,
    save_gif,
    text,
    width,
)

PAGE = ART.parent / "assets" / "page"
SKY = ("a9d0d6", "7db4c8")
STONE = ("d6dfdb", "bccac9")

# My own projects get the full width. Field, shadow on it, title, line, button.
FEATURES = {
    "claynotes": (("7db4c8", "4c93b4"), "Claynotes", "Turns your own files into notes, quizzes and flashcards.", "Open Claynotes"),
    "cafe-nahum": (
        ("ecc09a", "d98f6c"),
        "Café Nahum POS",
        "A register for one tablet, bad internet and handwritten receipts.",
        "Open the register",
    ),
}
# Team projects share one quiet colour, two to a row.
TEAM = {
    "shuttlesense": ("ShuttleSense", "Watches badminton videos and tells players what to fix."),
    "resq": ("ResQ", "Report an emergency by tapping icons."),
    "lugarithm": ("Lugarithm", "A jeepney road trip that teaches you to code."),
    "procurechain": ("ProcureChain", "Tracks town budgets and flags tampered documents."),
}
LINKS = {
    "email": (("8cc3c2", "5ba4a8"), "Gmail", "znebdelariman@gmail.com"),
    "instagram": (("ecc09a", "d98f6c"), "Instagram", "@nebnebz"),
    "facebook": (("a9d0d6", "7db4c8"), "Facebook", "zneb.delariman"),
}
SIGNS = {
    "sign-projects": ("Projects", "ls projects/"),
    "sign-team": ("Built with friends", None),
    "sign-contributions": ("Contributions", "./contributions.sh"),
    "sign-stack": ("What I use", "stack --list"),
    "sign-links": ("Say hello", "./links.sh"),
}
PLATES = {
    "desk": ("HTML", "CSS", "JavaScript", "TypeScript", "Python", "NumPy", "Java", "C++"),
    "phone": ("JavaScript", "Python", "HTML", "CSS", "TypeScript", "NumPy", "Java", "C++"),
}
SKIN = {"c9aca2": "dca583", "b8ab9c": "dca583", "ab8580": "c48a6c", "9fb1b5": "dca583", "bccac9": "ecc09a"}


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
    signs = json.loads((HERE / "r" / folder / f"s{t:02d}.json").read_text())
    for key, (x, y, col, down, _) in signs.items():
        word = key.rstrip("0123456789")
        if word in ("RESQ", "LUGARITHM") and down is not None:
            iso_text(q, ids, word, x, y, np.array(col), "a8474a" if word == "RESQ" else INK, down, 1 if "phone" in folder else 2)
    return q, floor


def button(frame, x, y, label):
    w = width(label) + 76
    rect(frame, x, y + 6, w, 58, "4e6373")
    rect(frame, x, y, w, 58, INK)
    end = text(frame, x + 24, y + 19, label, PAPER)
    for k in range(5):  # arrow
        rect(frame, end + 12 + 2 * k, y + 19 + 2 * k, 4, 2, PAPER)
        rect(frame, end + 12 + 2 * k, y + 37 - 2 * k, 4, 2, PAPER)


def feature(name, size, t):
    (field, shadow), title, line, action = FEATURES[name]
    q, _ = scene(f"{name}-{size}", t, field, shadow)
    if size == "desk":
        frame = np.hstack([blank(1280 - q.shape[1], q.shape[0], field), q])
        text(frame, 56, 92, title, INK, ("Jersey15", 86))
        y = paragraph(frame, 58, 172, line, 480, INK, leading=36)
        button(frame, 58, y + 30, action)
    else:
        frame = np.vstack([blank(640, 176, field), q[:-16]])
        text(frame, 30, 34, title, INK, ("Jersey15", 76))
        paragraph(frame, 32, 100, line, 580, INK)
    return margin(rounded(frame), bottom=20)


def team(name, size, t):
    title, line = TEAM[name]
    q, _ = scene(f"{name}-{size}", t, *STONE)
    desk = size == "desk"
    frame = np.vstack([q, blank(q.shape[1], 150 if desk else 186, STONE[0])])
    y = q.shape[0] + (8 if desk else 4)
    text(frame, 32 if desk else 20, y, title, INK, TITLE if desk else ("Jersey15", 48))
    paragraph(frame, 34 if desk else 21, y + (58 if desk else 46), line, frame.shape[1] - (60 if desk else 36), "3b4d5e")
    left = list(TEAM).index(name) % 2 == 0
    return margin(rounded(frame), left=0 if left else 10, right=10 if left else 0, bottom=20)


def icon(name, side=72):
    """The app's own mark, redrawn on a 24 by 24 grid."""
    n, k = 24, side // 24
    art = Image.fromarray(blank(n, n))
    draw = ImageDraw.Draw(art)
    c = lambda color: INDEX[color]
    if name == "email":
        draw.rectangle((0, 0, 23, 23), fill=c(PAPER))
        draw.rectangle((3, 7, 6, 19), fill=c("4285f4"))
        draw.rectangle((17, 7, 20, 19), fill=c("34a853"))
        draw.polygon([(3, 5), (6, 5), (12, 10), (17, 5), (20, 5), (20, 8), (12, 15), (3, 8)], fill=c("ea4335"))
        draw.rectangle((3, 5, 6, 8), fill=c("c5221f"))
        draw.rectangle((17, 5, 20, 8), fill=c("fbbc04"))
    elif name == "instagram":
        pixels = np.asarray(art).copy()
        ramp = ("feda75", "fa7e1e", "d62976", "962fbf", "4f5bd5")
        for y in range(n):
            for x in range(n):
                away = math.hypot(x - 6, y - 25) / 28
                pixels[y, x] = c(ramp[min(4, int(away * 5))])
        art = Image.fromarray(pixels)
        draw = ImageDraw.Draw(art)
        draw.rounded_rectangle((4, 4, 19, 19), 4, outline=c(PAPER), width=2)
        draw.ellipse((8, 8, 15, 15), outline=c(PAPER), width=2)
        draw.point([(16, 7), (17, 7), (16, 6), (17, 6)], fill=c(PAPER))
    else:
        draw.rectangle((0, 0, 23, 23), fill=c("1877f2"))
        draw.rectangle((12, 7, 15, 23), fill=c(PAPER))
        draw.rectangle((9, 11, 18, 14), fill=c(PAPER))
        draw.rectangle((13, 4, 18, 7), fill=c(PAPER))
        draw.point([(12, 5), (12, 6), (12, 4)], fill=c(PAPER))
        draw.point([(12, 4)], fill=c("1877f2"))
    return np.kron(rounded(np.asarray(art).copy(), 1), np.ones((k, k), np.uint8))


def link(name, size, t):
    (field, shadow), title, handle = LINKS[name]
    q, _ = scene(f"{name}-{size}", t, field, shadow)
    W = q.shape[1]
    if size == "desk":
        frame = np.vstack([blank(W, 150, field), q])
        paste(frame, icon(name), 28, 28)
        text(frame, 118, 36, title, INK, TITLE)
        text(frame, 30, 122, handle, INK)
    else:
        frame = np.vstack([blank(W, 200, field), q])
        paste(frame, icon(name), 66, 18)
        text(frame, W / 2, 106, title, INK, ("Jersey15", 43), "center")
        for i, part in enumerate(handle.replace("@gmail", " @gmail").split()):
            text(frame, W / 2, 150 + 28 * i, part, INK, align="center")
    column = list(LINKS).index(name)
    gap = 426 - W if size == "desk" else 213 - W
    left = (0, gap // 2, gap)[column]
    return margin(rounded(frame), left=left, right=gap - left)


def whoami(size, t):
    field, quiet = SKY[0], "3b4d5e"
    q, floor = scene("whoami-desk", t, *SKY)
    q[floor] = INDEX[field]
    face = q[:366]
    for grey, tone in SKIN.items():  # no grey shadows on the skin
        face[(face == INDEX[grey]) & ~floor[:366]] = INDEX[tone]
    roles = (("Full-stack web", "245a80"), ("Data science", "a8474a"), ("Machine learning", "33614f"))
    line = "I study computer science at West Visayas State University. I build useful software, explore data and learn in public."
    if size == "desk":
        frame = blank(1280, 524, field)
        frame[24:, 28:548] = q
        x, y = 580, 72
        prompt(frame, x, y, "./whoami.sh", INK, quiet, t)
        text(frame, x - 2, y + 52, "Zneb Delariman", INK, ("Jersey15", 108))
        y = paragraph(frame, x, y + 164, line, 650, INK, leading=34) + 22
        for label, color in roles:
            w = width(label) + 28
            rect(frame, x, y, w, 44, color)
            text(frame, x + 14, y + 12, label, PAPER)
            x += w + 10
    else:
        frame = blank(640, 790, field)
        frame[290:, 148:640] = q[:, :492]
        prompt(frame, 28, 34, "./whoami.sh", INK, quiet, t)
        text(frame, 26, 80, "Zneb Delariman", INK, ("Jersey15", 86))
        paragraph(frame, 28, 156, line, 590, INK)
        y = 790 - 3 * 54 - 14
        for label, color in roles:
            rect(frame, 28, y, width(label) + 28, 44, color)
            text(frame, 42, y + 12, label, PAPER)
            y += 54
    return rounded(frame)


def stack(size, t):
    field = ("8cc3c2", "5ba4a8")
    q, _ = scene("stack-desk" if size == "desk" else "stack-phone-phone", t, *field)
    W = q.shape[1]
    unit = 80 if size == "desk" else 68
    widths = (52, 46, 74, 74, 54, 54, 46, 46) if size == "desk" else (74, 54, 46, 46)
    left = W / 2 - (2 * sum(widths) + 2.07 * unit) / 2
    # the words bounce with the body (see roll() in cards.py)
    bounce = 0.045 * (t % 2) + 0.02 * math.sin(math.tau * t / 30 * 3)
    first = (202 if size == "desk" else 188) - round(bounce * unit)
    for n, word in enumerate(PLATES[size]):
        row, i = divmod(n, len(widths))
        text(q, left + 2 * sum(widths[:i]) + widths[i], first + row * round(0.62 * unit), word, PAPER, align="center")
    return rounded(np.vstack([blank(W, 24, field[0]), q]))


def sign(name, size):
    """A street sign for a heading, so every section starts the same way."""
    title, command = SIGNS[name]
    minor = command is None
    face = ("Jersey15", 54 if minor else 76)
    h = 74 if minor else 96
    frame = blank(1280 if size == "desk" else 640, h)
    w = width(title, face) + 64
    plate = blank(w, h, "33614f" if minor else "245a80")
    for y, x, dy, dx in ((6, 6, 3, w - 12), (h - 9, 6, 3, w - 12), (6, 6, h - 12, 3), (6, w - 9, h - 12, 3)):
        plate[y : y + dy, x : x + dx] = INDEX[PAPER]
    text(plate, 32, round(h / 2 - face[1] * 0.3), title, PAPER, face)
    frame[:, :w] = rounded(plate, 2)
    if command and size == "desk":
        tab = blank(width("$ " + command) + 44, 52, INK)
        x = text(tab, 22, 17, "$ ", "8cc3c2")
        text(tab, x, 17, command, PAPER)
        frame[(h - 52) // 2 : (h + 52) // 2, w : w + tab.shape[1]] = tab
    return frame


def make(job):
    name, size, t = job
    for group, draw in ((FEATURES, feature), (TEAM, team), (LINKS, link)):
        if name in group:
            return draw(name, size, t)
    return {"whoami": whoami, "stack": stack}[name](size, t)


if __name__ == "__main__":
    known = [*FEATURES, *TEAM, *LINKS, "whoami", "stack", *SIGNS]
    names = [a for a in sys.argv[1:] if a in known] or known
    PAGE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        for name in names:
            for size in ("desk", "phone"):
                out = PAGE / (f"{name}.gif" if size == "desk" else f"{name}-phone.gif")
                if name in SIGNS:
                    save_gif([sign(name, size)], out)
                    out.unlink()
                    continue
                count = 60 if name == "whoami" else 30
                save_gif(steady(list(pool.map(make, [(name, size, t) for t in range(count)]))), out)
                print(out.name, out.stat().st_size // 1024, "KB")
