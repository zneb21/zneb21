"""Drawing tools for the page, and the contributions panel.

Pictures are arrays of palette indexes, so no pixel is ever blended. Index 255 is see-through.
"""

import datetime as dt
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import GifImagePlugin, Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parent.parent / "art"
COLORS = json.loads((ART / "palette.json").read_text())
SCENE, PALETTE = COLORS["scene"], COLORS["scene"] + COLORS["brands"]
INDEX = {color: i for i, color in enumerate(PALETTE)}
CLEAR = 255
FRAME_MS = 90
FRAMES = 60

INK, PAPER = "1f2a36", "fbfbf4"
BODY, TITLE = ("Jersey10", 32), ("Jersey15", 64)


# drawing


@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(ART / "fonts" / f"{name}.ttf"), size)


def width(string, face=BODY):
    return round(font(*face).getlength(string))


def blank(w, h, color=None):
    return np.full((h, w), CLEAR if color is None else INDEX[color], np.uint8)


def rect(frame, x, y, w, h, color):
    x, y, w, h = round(x), round(y), round(w), round(h)
    frame[max(0, y) : max(0, y + h), max(0, x) : max(0, x + w)] = INDEX[color]


def text(frame, x, y, string, color, face=BODY, align="left"):
    """y is the top of the capitals. Returns the x where the text ends."""
    f = font(*face)
    w = width(string, face)
    x = round(x - (w if align == "right" else w / 2 if align == "center" else 0))
    top = f.getbbox("H")[1]
    mask = Image.new("1", (w + 16, face[1] * 2))
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "1"
    draw.text((4, face[1] // 2 - top), string, font=f, fill=1)
    ys, xs = np.nonzero(np.asarray(mask))
    ys, xs = ys + y - face[1] // 2, xs + x - 4
    keep = (ys >= 0) & (ys < frame.shape[0]) & (xs >= 0) & (xs < frame.shape[1])
    frame[ys[keep], xs[keep]] = INDEX[color]
    return x + w


def number(frame, x, y, string, color, face=BODY):
    """Centred small figures, set a little looser so 115 does not close up."""
    x = round(x - (sum(width(c, face) for c in string) + 2 * len(string) - 2) / 2)
    for char in string:
        x = text(frame, x, y, char, color, face) + 2


def fill(string, limit, face=BODY):
    lines = [""]
    for word in string.split():
        trial = (lines[-1] + " " + word).strip()
        if width(trial, face) > limit and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def wrap(string, limit, face=BODY):
    """Break into as few lines as fit, then even them out so no word is left alone."""
    lines = fill(string, limit, face)
    while limit > 80 and len(fill(string, limit - 8, face)) == len(lines):
        limit -= 8
        lines = fill(string, limit, face)
    return lines


def paragraph(frame, x, y, string, limit, color, face=BODY, leading=32):
    for line in wrap(string, limit, face):
        text(frame, x, y, line, color, face)
        y += leading
    return y


def prompt(frame, x, y, command, color, dim, t=0):
    x = text(frame, x, y, "zneb21@github ~ $ ", dim) + 2
    x = text(frame, x, y, command, color)
    if t % 12 < 7:
        rect(frame, x + 8, y - 2, 12, 22, color)


def poly(frame, points, color):
    image = Image.fromarray(frame)
    ImageDraw.Draw(image).polygon([(round(a), round(b)) for a, b in points], fill=INDEX[color])
    frame[:] = np.asarray(image)


def rounded(frame, step=4, color=CLEAR):
    """Step the corners in, the way a pixel artist rounds a box."""
    H, W = frame.shape
    for row, cut in enumerate((5, 3, 2, 1, 1)):
        for y in (slice(row * step, (row + 1) * step), slice(H - (row + 1) * step, H - row * step)):
            frame[y, : cut * step] = color
            frame[y, W - cut * step :] = color
    return frame


def margin(frame, left=0, top=0, right=0, bottom=0):
    return np.pad(frame, ((top, bottom), (left, right)), constant_values=CLEAR)


def save_gif(frames, path, still=True):
    """Store each frame as only the pixels that changed, and a still for visitors who ask for less motion."""
    flat = [int(color[i : i + 2], 16) for color in PALETTE for i in (0, 2, 4)]
    flat += [0] * (3 * WATER - len(flat))
    flat = flat * 4  # marked colours look like the plain ones
    images, previous = [], None
    for frame in frames:
        delta = frame if previous is None else np.where(frame == previous, CLEAR, frame)
        previous = frame
        image = Image.fromarray(delta.astype(np.uint8)).convert("P")
        image.putpalette(flat)
        images.append(image)
    if still:
        images[0].copy().save(Path(path).with_suffix(".png"), optimize=True, transparency=CLEAR)
    with open(path, "wb") as file:
        for chunk in GifImagePlugin.getheader(images[0].copy(), info={"loop": 0, "duration": FRAME_MS, "background": CLEAR})[0]:
            file.write(chunk)
        file.write(b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00")
        for image in images:
            for chunk in GifImagePlugin.getdata(image, duration=FRAME_MS, disposal=1, transparency=CLEAR):
                file.write(chunk)
        file.write(b";")


# the riverside street

WATER, WALL = 64, 128  # added to a colour in art/street.gif to say what the pixel belongs to
GLYPHS = {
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
        ",": "00 00 00 00 01 10",
        " ": "00 00 00 00 00",
    }.items()
}
LILIES = ((12, 6, "65a07a", "8fbd92"), (17, 9, "65a07a", "8fbd92"), (22, 11, "8fbd92", "bcd6ae"), (27, 14, "8fbd92", "bcd6ae"))
STREET = {"street": (0, 0, 1280, 1240), "street-phone": (240, 60, 1280, 1240)}


def load_street(path):
    """The animated street without any numbers on it, and where its water and wall are."""
    GifImagePlugin.LOADING_STRATEGY = GifImagePlugin.LoadingStrategy.RGB_AFTER_DIFFERENT_PALETTE_ONLY
    with Image.open(path) as image:
        frames = []
        for t in range(image.n_frames):
            image.seek(t)
            frames.append(np.asarray(image).copy())
    return frames


def wall_text(frame, wall, value, x, y, color, size):
    """Lettering that climbs with the quay wall, two pixels along for one up."""
    start = x
    for char in value:
        rows = GLYPHS[char]
        for j, row in enumerate(rows):
            for i, bit in enumerate(row):
                for a in range(size * (bit == "1")):
                    px = x + i * size + a
                    top = y + j * size - (px - start) // 2
                    spot = np.s_[max(0, top) : max(0, top + size), px]
                    if 0 <= px < frame.shape[1]:
                        frame[spot][wall[spot]] = INDEX[color]
        x += (len(rows[0]) + 1) * size
    return x


def text_width(value, size):
    return sum((len(GLYPHS[char][0]) + 1) * size for char in value) - size


def lily(frame, water, x, y, level):
    """One day on the river. It only covers open water, so boats and fish pass over it."""
    w, h, fill, light = LILIES[level]
    top, left = y - h, x - w
    j, i = np.mgrid[top : y + h + 3, left : x + w + 1]
    inside = (0 <= j) & (j < frame.shape[0]) & (0 <= i) & (i < frame.shape[1])
    j, i = j[inside], i[inside]
    dx, dy = (i - x) / (w / 2), (j - y) / (h / 2)
    leaf = dx**2 + dy**2 <= 1
    leaf &= ~((dx > 0.1) & (abs(dy - 0.1) < dx * 0.32))  # the notch
    rim = leaf & (dx**2 + ((j + 1.5 - y) / (h / 2)) ** 2 > 1)
    shade = dx**2 + ((j - 3 - y) / (h / 2)) ** 2 <= 1
    glow = leaf & (dx**2 + ((j - 1.2 - y) / (h / 2)) ** 2 > 1)
    for part, color in ((shade, "2f769f"), (leaf, fill), (glow, light), (rim, "477f64")):
        part = part & water[j, i]
        frame[j[part], i[part]] = INDEX[color]
    if level == 3:  # the busiest days flower
        for petal, color in (((0, -4, 13, 5), "c9aca2"), ((0, -5, 9, 6), PAPER), ((0, -5, 3, 2), "ecc09a")):
            px, py, pw, ph = petal
            part = ((i - x - px) / (pw / 2)) ** 2 + ((j - y - py) / (ph / 2)) ** 2 <= 1
            part &= water[j, i]
            frame[j[part], i[part]] = INDEX[color]


def street(base, days, t, phone=False):
    """The year on the riverside: its totals along the wall, a lily pad on the water for each active day."""
    zone, frame = base & 0xC0, base & 0x3F
    water, wall = zone == WATER, zone == WALL
    total, streak = sum(days.values()), longest_streak(days)
    if phone:
        size, middle = 6, 760
        words = (f"{total:,} CONTRIBUTIONS", f"{streak} DAY STREAK")
    else:
        size, middle = 5, 660
        words = (f"{total:,} CONTRIBUTIONS THIS YEAR", f"BEST STREAK {streak} DAY{'S' * (streak != 1)}")
    x = middle - (sum(text_width(word, size) for word in words) + 44) // 2
    for word, color in zip(words, ("245a80", "a8474a")):
        wall_text(frame, wall, word, x, 900 - (x - 400) // 2 - size * 5 // 2, color, size)
        x += text_width(word, size) + 44

    # 53 weeks along the river, 7 days across it
    dates = sorted(days)
    offset = (dt.date.fromisoformat(dates[0]).weekday() + 1) % 7
    cuts = busy_cuts(days)
    cells = [(*divmod(n + offset, 7), date) for n, date in enumerate(dates)]
    for week, day, date in sorted(cells, key=lambda cell: (cell[1] - cell[0], cell[1])):
        x, y = 256 + week * 14 + day * 24, 1140 - week * 7 + day * 12
        if days[date]:
            bob = math.sin(math.tau * (t / FRAMES * 2 + week * 0.05 + day * 0.1)) > 0.6
            lily(frame, water, x, y + bob, sum(days[date] > cut for cut in cuts))
        else:
            dot = np.s_[y : y + 2, x : x + 3]
            frame[dot][water[dot]] = INDEX["7db4c8"]
    x0, y0, x1, y1 = STREET["street-phone" if phone else "street"]
    return rounded(frame[y0:y1, x0:x1].copy())


def busy_cuts(days):
    """The counts that separate a quiet day from a busier one, for the four sizes of lily pad."""
    active = sorted(count for count in days.values() if count)
    return [active[int(len(active) * share)] for share in (0.4, 0.7, 0.88)] if active else []


# the contributions street


def by_month(days):
    months = {}
    for date in sorted(days):
        months.setdefault(date[:7], []).append((dt.date.fromisoformat(date), days[date]))
    return list(months.values())


def longest_streak(days):
    run = best = 0
    for date in sorted(days):
        run = run + 1 if days[date] else 0
        best = max(best, run)
    return best


# walls lit, walls in shade, sills, arcade lit, arcade in shade, roof lit, roof in shade
LOOKS = [
    ("fbfbf4", "bccac9", "d6dfdb", "245a80", "1c3f5c", "7db4c8", "4c93b4"),
    ("a9d0d6", "5ba4a8", "8cc3c2", "1d4f55", "24473f", "d98f6c", "c9665f"),
    ("d6dfdb", "82979f", "bccac9", "a8474a", "7b3338", "5ba4a8", "3a8790"),
    ("ecc09a", "ab8580", "c9aca2", "33614f", "24473f", "82979f", "667d8b"),
    ("bcd6ae", "65a07a", "8fbd92", "245a80", "1c3f5c", "c9665f", "a8474a"),
]


def building(frame, cx, base, half, floors, storey, look, seed, t, crown):
    """An isometric corner building. (cx, base) is the corner nearest to us. Returns the y of its top."""
    lit, shade, sill, arcade, arcade_dark, roof, roof_dark = LOOKS[look]
    tall = floors * storey + 6
    for dx in range(half):
        for side in (-1, 1):
            x = cx - 1 - dx if side < 0 else cx + dx
            if not 0 <= x < frame.shape[1]:
                continue
            foot = base - dx // 2
            frame[foot - tall : foot, x] = INDEX[lit if side < 0 else shade]
            frame[foot - storey : foot, x] = INDEX[arcade if side < 0 else arcade_dark]
            for f in range(floors):
                y = foot - f * storey
                if f:
                    frame[y - 2 : y, x] = INDEX[sill if side < 0 else "9fb1b5" if look != 1 else "3a8790"]
                if 3 <= dx % 13 <= 9 and dx < half - 2:
                    tall_pane = storey - 9
                    glow = (seed * 7 + f * 5 + dx // 13 * 3 + (side > 0) * 11) % 13 == (t // 15 + seed) % 4
                    pane = INK if f == 0 else "ecc09a" if glow else "3b4d5e" if side < 0 else "2c3b4a"
                    frame[y - 5 - tall_pane : y - (5 if f else 0), x] = INDEX[pane]
            frame[foot - tall - 3 : foot - tall + 1, x] = INDEX[PAPER if side < 0 else "d6dfdb"]
    top, peak = base - tall - 2, half // 2 + 5
    e, back = half + 3, top - half
    ridge = (cx, top - half // 2 - peak)
    poly(frame, [(cx, back), (cx - e, top - half // 2), ridge], roof)
    poly(frame, [(cx - e, top - half // 2), (cx - 1, top), ridge], roof)
    poly(frame, [(cx + e, top - half // 2), (cx, top), ridge], roof_dark)
    x, y = ridge
    if crown:
        rect(frame, x, y - 32, 2, 34, "2c3b4a")
        for i in range(24):
            lift = 2.6 * math.sin(math.tau * (t / FRAMES * 4 - i * 0.05)) * i / 24
            rect(frame, x + 2 + i, y - 32 + lift, 1, 8, "2f769f")
            rect(frame, x + 2 + i, y - 24 + lift, 1, 7, "c9665f")
        y -= 32
    return y


def tree(frame, x, ground, t):
    rect(frame, x - 2, ground - 40, 4, 24, "6b5f59")
    sway = round(1.4 * math.sin(math.tau * t / FRAMES))
    for r, dx, dy, color in ((14, 0, -48, "477f64"), (11, -2, -53, "65a07a"), (6, -4, -57, "8fbd92")):
        for yy in range(-r, r + 1):
            w = (r * r - yy * yy) ** 0.5
            rect(frame, x + dx + sway - w, ground + dy + yy, 2 * w, 1, color)


FROG = """
..oo...oo..
.owko.owko.
.oggggggggo
oggggggggggo
oglllllllggo
.oggggggggo.
oggo.ll.oggo
.oo......oo.
"""
FROG_INK = {"o": "33614f", "g": "65a07a", "l": "bcd6ae", "w": PAPER, "k": INK}


def frog(frame, x, y, t):
    """Sits on the newest pad. Blinks twice a loop and hops once."""
    hop = round(16 * math.sin(math.pi * (t - 40) / 8)) if 40 < t < 48 else 0
    blink = t % 30 in (12, 13)
    for j, row in enumerate(FROG.split()):
        for i, cell in enumerate(row):
            if cell != ".":
                color = "65a07a" if blink and cell in "wk" else FROG_INK[cell]
                rect(frame, x - 18 + i * 3, y - 24 - hop + j * 3, 3, 3, color)


def big_pad(frame, x, y, w, count, level, t):
    """One recent day, large enough to carry its count."""
    h = w * 0.56
    fill, light = (("65a07a", "8fbd92"), ("65a07a", "8fbd92"), ("8fbd92", "bcd6ae"), ("8fbd92", "bcd6ae"))[level]
    top, left = int(y - h), int(x - w)
    j, i = np.mgrid[top : int(y + h), left : int(x + w)]
    inside = (0 <= j) & (j < frame.shape[0]) & (0 <= i) & (i < frame.shape[1])
    j, i = j[inside], i[inside]

    def oval(dy=0, grow=0):
        return ((i - x) / (w / 2 + grow)) ** 2 + ((j - y - dy) / (h / 2 + grow * 0.56)) ** 2 <= 1

    ring = 5 + 5 * (t % 30) / 30  # a ripple spreads from each pad
    leaf = oval() & ~((i - x > w * 0.3) & (abs(j - y + h * 0.12) < (i - x - w * 0.3) * 0.5))
    for part, color in (
        (oval(0, ring) & ~oval(0, ring - 2), "7db4c8"),
        (oval(5), "245a80"),
        (leaf, "33614f"),
        (leaf & oval(-3), fill),
        (leaf & oval(-3) & ~oval(3), light),
    ):
        frame[j[part], i[part]] = INDEX[color]
    if level == 3:  # the busiest days flower
        fx, fy = round(x - w * 0.36), round(y - h * 0.42)
        for dx, dy, pw, ph, color in (
            (-10, -3, 20, 8, "c9aca2"),
            (-7, -8, 14, 11, PAPER),
            (-10, -5, 5, 6, PAPER),
            (5, -5, 5, 6, PAPER),
            (-2, -5, 4, 5, "ecc09a"),
        ):
            rect(frame, fx + dx, fy + dy, pw, ph, color)
    text(frame, x, y - 9, str(count), INK, align="center")


def recent_days(frame, days, top, m, t, phone):
    """The latest days up close: the busier the day, the bigger its lily pad."""
    dates = sorted(days)[-7 if phone else -14 :]
    text(frame, m, top + 18, "The last 7 days" if phone else "The last two weeks", PAPER)
    last = dt.date.fromisoformat(dates[-1])
    text(frame, frame.shape[1] - m, top + 18, f"Updated {last:%b} {last.day}", "d6dfdb", align="right")
    cuts, most = busy_cuts(days), max(days.values())
    pitch = (frame.shape[1] - 2 * m) / len(dates)
    for i, date in enumerate(dates):
        x, y, count = round(m + pitch * (i + 0.5)), top + 98, days[date]
        if count:
            y += round(1.5 * math.sin(math.tau * (t / FRAMES * 2 + i * 0.13)))
            w = 46 + 32 * math.log1p(count) / math.log1p(most)
            big_pad(frame, x, y, w, count, sum(count > cut for cut in cuts), t + i * 7)
            if i == len(dates) - 1:
                frog(frame, x + 12, y - w * 0.56 / 2 + 1, t)
        else:  # a day off leaves only a ripple
            rect(frame, x - 9, y, 18, 2, "7db4c8")
            rect(frame, x - 4, y + 5, 8, 2, "7db4c8")
        text(frame, x, top + 138, f"{dt.date.fromisoformat(date):%a}", PAPER, align="center")


def card(w, h, color):
    return rounded(blank(w, h, color), 3)


def flip_board(value, label, w, h, t):
    """A terminal's split-flap board. The digits riffle just before the loop ends, then settle."""
    board = card(w, h, INK)
    size, gap, comma = 74, 6, 26
    x = (w - sum(comma if c == "," else size for c in value) - gap * (len(value) - 1)) // 2
    for i, char in enumerate(value):
        if char == ",":
            rect(board, x + 8, 104, 10, 10, PAPER)
            rect(board, x + 8, 114, 5, 7, PAPER)
            x += comma + gap
            continue
        start = 34 + i * 3
        turning = start <= t < start + 11
        shown = str((int(char) + (t - start) * 3 + 1) % 10) if turning else char
        rect(board, x, 22, size, 104, "3b4d5e")
        rect(board, x, 22, size, 52, "4e6373")
        text(board, x + size / 2, 36, shown, PAPER, ("Jersey15", 129), "center")
        if turning and t % 2:  # a flap on its way down
            rect(board, x, 62, size, 24, "667d8b")
        rect(board, x, 73, size, 3, INK)
        rect(board, x - 2, 68, 4, 13, "82979f")
        rect(board, x + size - 2, 68, 4, 13, "82979f")
        x += size + gap
    text(board, w / 2, h - 46, label, "ecc09a", align="center")
    return board


def share_card(count, year, w, h, t):
    """Active days, with a bar for how much of the year that is."""
    tile = card(w, h, "33614f")
    text(tile, 18, 24, str(count), PAPER, ("Jersey15", 86))
    blocks = (w - 34) // 14
    lit = max(1, round(blocks * count / year)) if count else 0
    for i in range(blocks):
        shine = i < lit and int(t / FRAMES * 2 * (lit + 6)) % (lit + 6) == i
        rect(tile, 18 + i * 14, 96, 10, 24, PAPER if shine else "bcd6ae" if i < lit else "477f64")
    text(tile, 18, h - 46, "active days", PAPER)
    return tile


def streak_card(streak, w, h, t):
    """The longest run of days: one lantern each, up to twelve."""
    tile = card(w, h, "a8474a")
    text(tile, 18, 24, str(streak), PAPER, ("Jersey15", 86))
    n = max(1, min(12, streak))
    for x in range(w):
        rect(tile, x, 92 + 10 * (1 - (2 * x / w - 1) ** 2), 1, 2, "4d3a42")
    step = (w - 36) / n
    for i in range(min(n, streak)):
        cx = 18 + step * (i + 0.5)
        y = 94 + 10 * (1 - (2 * cx / w - 1) ** 2)
        cx += 1.6 * math.sin(math.tau * (t / FRAMES * 2 - i * 0.09))
        bright = int(t / FRAMES * 2 * (n + 5)) % (n + 5) == i
        half = min(6, step / 2 - 2)
        rect(tile, cx - half + 2, y + 2, 2 * half - 4, 20, PAPER if bright else "ecc09a")
        rect(tile, cx - half, y + 5, 2 * half, 14, PAPER if bright else "ecc09a")
        rect(tile, cx - 1, y + 5, 2, 14, "d98f6c")
        rect(tile, cx - 1, y + 22, 2, 5, "4d3a42")
    text(tile, 18, h - 46, "days in a row", PAPER)
    return tile


def busiest_card(count, day, w, h, t):
    """The busiest day, on a page from a tear-off calendar."""
    tile = card(w, h, "245a80")
    text(tile, 18, 24, str(count), PAPER, ("Jersey15", 72 if count > 99 and w < 200 else 86))
    page_w = 54 if w < 200 else 64
    x, y = w - page_w - 14, 24
    rect(tile, x + 4, y + 5, page_w, 64, "1c3f5c")
    rect(tile, x, y, page_w, 64, PAPER)
    rect(tile, x, y, page_w, 24, "c9665f")
    lift = max(0, 1 - abs(t - 50) / 5)  # the corner lifts in a draught
    for i in range(round(6 + 12 * lift)):
        rect(tile, x + page_w - round(6 + 12 * lift) + i, y + 63 - i, 20, 1, "245a80")
        rect(tile, x + page_w - round(6 + 12 * lift), y + 63 - i, round(6 + 12 * lift) - i, 1, "bccac9")
    text(tile, x + page_w / 2, y + 3, f"{day:%b}", PAPER, align="center")
    text(tile, x + page_w / 2, y + 32, str(day.day), INK, ("Jersey15", 43), "center")
    for i, (dx, dy) in enumerate(((26, 94), (60, 112), (94, 96))):
        k = (t // 5 + i * 2) % 6
        arm = (0, 2, 5, 7, 4, 1)[k]
        rect(tile, dx - arm, dy, 2 * arm + 2, 2, "ecc09a")
        rect(tile, dx, dy - arm, 2, 2 * arm + 2, "ecc09a")
    text(tile, 18, h - 46, "in one day", PAPER)
    return tile


def paste(frame, art, x, y):
    part = frame[y : y + art.shape[0], x : x + art.shape[1]]
    part[art != CLEAR] = art[art != CLEAR]


def contributions(days, t, phone=False):
    months = by_month(days)
    total, active = sum(days.values()), sorted(v for v in days.values() if v)
    busiest = max(days, key=days.get)
    day = dt.date.fromisoformat(busiest)
    W, H = (640, 1090) if phone else (1280, 960)
    m = 28 if phone else 48
    sky = "eef2ec"
    frame = blank(W, H, sky)
    ground = H - 240

    # what the year adds up to: a board for the total, a card for each fact
    gap, h = (16, 184) if phone else (20, 184)
    board = W - 2 * m if phone else 452
    side = (W - 2 * m - 2 * gap) // 3 if phone else (W - 2 * m - board - 3 * gap) // 3
    paste(frame, flip_board(f"{total:,}", "contributions in the last year", board, h, t), m, m)
    x, y = (m, m + h + gap) if phone else (m + board + gap, m)
    for tile in (
        share_card(len(active), len(days), side, h, t),
        streak_card(longest_streak(days), side, h, t),
        busiest_card(days[busiest], day, side, h, t),
    ):
        paste(frame, tile, x, y)
        x += side + gap

    # pavement, quay wall, river
    rect(frame, 0, ground - 48, W, 92, "bccac9")
    rect(frame, 0, ground + 40, W, 5, PAPER)
    rect(frame, 0, ground + 45, W, 12, "82979f")
    rect(frame, 0, ground + 57, W, H, "4c93b4")
    for i in range(10 if phone else 18):
        a, b = int((i * 0.618 % 1) * W), ground + 108 + int((i * 0.755 % 1) * 70)
        rect(frame, a, b, 6 + 8 * (0.5 + 0.5 * math.sin(math.tau * (t / FRAMES + i * 0.23))), 2, "7db4c8")
    recent_days(frame, days, ground + 57, m, t, phone)

    # one lot per month: a floor for each active day
    pitch = (W - 2 * (m - 12)) / len(months)
    half = int(pitch / 2) - (2 if phone else 10)
    floors = [sum(count > 0 for _, count in month) for month in months]
    most = max(1, *floors)
    storey = max(11, min(20, (260 if phone else 276) // most))
    for i, month in enumerate(months):
        cx = round(m - 12 + pitch * (i + 0.5))
        if floors[i]:
            y = building(frame, cx, ground, half, floors[i], storey, i % len(LOOKS), i, t, floors[i] == most)
            number(frame, cx, y - 26, f"{sum(count for _, count in month):,}", INK)
        else:  # a quiet month is an empty lot with a tree
            for dy in range(-half // 2, half // 2 + 1):
                w = half - 2 * abs(dy)
                rect(frame, cx - w, ground - half // 2 + dy, 2 * w, 1, "8fbd92")
            tree(frame, cx, ground - half // 2 + 14, t)
        if not phone or i % 2 == 0:
            text(frame, cx, ground + 10, f"{month[0][0]:%b}", INK, align="center")
    text(frame, m, 432 if phone else 256, "Each floor is a day I contributed.", INK)

    # three egrets cross the sky once per loop
    for i in range(3):
        x = (W + 200) * t / FRAMES - 100 - i * 34
        y = ground - (340 if phone else 330) + (i % 2) * 16 + 6 * math.sin(math.tau * t / FRAMES * 2 + i)
        wing = round(7 * math.sin(math.tau * t / FRAMES * 10 + i))
        for k in range(10):
            rect(frame, x - k, y - wing * k / 10, 1, 3, "9fb1b5")
            rect(frame, x + k, y - wing * k / 10, 1, 3, "82979f")
        rect(frame, x - 2, y, 9, 4, "82979f")
    return rounded(frame)
