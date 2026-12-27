"""Lettering and the contributions street. Everything is drawn as palette indexes, so no pixel is ever blended."""

import datetime as dt
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parent.parent / "art"
PALETTE = json.loads((ART / "palette.json").read_text())
INDEX = {"%02x%02x%02x" % tuple(color): i for i, color in enumerate(PALETTE)}
FRAMES = 24

BODY, HEAD, HUGE = ("Jersey10", 16), ("Jersey15", 32), ("Jersey25", 75)


@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(ART / "fonts" / f"{name}.ttf"), size)


def width(string, face=BODY):
    return round(font(*face).getlength(string))


def blank(w, h, color):
    return np.full((h, w), INDEX[color], np.uint8)


def rect(frame, x, y, w, h, color):
    x, y = round(x), round(y)
    frame[max(0, y) : max(0, y + h), max(0, x) : max(0, x + w)] = INDEX[color]


def text(frame, x, y, string, color, face=BODY, align="left"):
    """y is the top of the capitals."""
    f = font(*face)
    w = width(string, face)
    x = round(x - (w if align == "right" else w / 2 if align == "center" else 0))
    top = f.getbbox("H")[1]
    mask = Image.new("1", (w + 8, face[1] * 2))
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "1"
    draw.text((2, face[1] // 2 - top), string, font=f, fill=1)
    m = np.asarray(mask)
    x0, y0 = x - 2, y - face[1] // 2
    ys, xs = np.nonzero(m)
    ys, xs = ys + y0, xs + x0
    keep = (ys >= 0) & (ys < frame.shape[0]) & (xs >= 0) & (xs < frame.shape[1])
    frame[ys[keep], xs[keep]] = INDEX[color]
    return x + w


def number(frame, x, y, string, color):
    """Centred small figures, set one pixel looser so 115 does not close up."""
    x = round(x - (sum(width(c) for c in string) + len(string) - 1) / 2)
    for char in string:
        x = text(frame, x, y, char, color) + 1


def wrap(string, limit, face=BODY):
    """Break into as few lines as fit, then even them out so no word is left alone."""
    lines = fill(string, limit, face)
    while limit > 40 and len(fill(string, limit - 4, face)) == len(lines):
        limit -= 4
        lines = fill(string, limit, face)
    return lines


def fill(string, limit, face=BODY):
    lines = [""]
    for word in string.split():
        trial = (lines[-1] + " " + word).strip()
        if width(trial, face) > limit and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def prompt(frame, x, y, command, color, dim, t=0):
    x = text(frame, x, y, "zneb21@github ~ $ ", dim) + 1
    x = text(frame, x, y, command, color)
    if t % 12 < 7:
        rect(frame, x + 4, y - 1, 6, 11, color)


def poly(frame, points, color):
    image = Image.fromarray(frame)
    ImageDraw.Draw(image).polygon([(round(a), round(b)) for a, b in points], fill=INDEX[color])
    frame[:] = np.asarray(image)


def by_month(days):
    months = {}
    for date in sorted(days):
        entry = months.setdefault(date[:7], [0, 0])
        entry[0] += days[date] > 0
        entry[1] += days[date]
    return [(dt.date.fromisoformat(key + "-01").strftime("%b"), *value) for key, value in sorted(months.items())]


# walls lit, walls in shade, sills, arcade lit, arcade in shade, roof lit, roof in shade
LOOKS = [
    ("fbfbf4", "bccac9", "d6dfdb", "245a80", "1c3f5c", "7db4c8", "4c93b4"),
    ("a9d0d6", "5ba4a8", "8cc3c2", "1d4f55", "24473f", "d98f6c", "c9665f"),
    ("d6dfdb", "82979f", "bccac9", "a8474a", "7b3338", "5ba4a8", "3a8790"),
    ("ecc09a", "ab8580", "c9aca2", "33614f", "24473f", "82979f", "667d8b"),
    ("bcd6ae", "65a07a", "8fbd92", "245a80", "1c3f5c", "c9665f", "a8474a"),
]


def building(frame, cx, base, half, floors, storey, look, seed, t, crown):
    """An isometric corner building. (cx, base) is the corner nearest to us."""
    lit, shade, sill, arcade, arcade_dark, roof, roof_dark = LOOKS[look]
    H, W = frame.shape
    tall = floors * storey + 3
    slope = lambda dx: dx // 2
    for dx in range(half):
        for side in (-1, 1):
            x = cx - 1 - dx if side < 0 else cx + dx
            if not 0 <= x < W:
                continue
            foot = base - slope(dx)
            wall_, ground = (lit, arcade) if side < 0 else (shade, arcade_dark)
            frame[foot - tall : foot, x] = INDEX[wall_]
            frame[foot - storey : foot, x] = INDEX[ground]
            u = dx % 6
            for f in range(floors):
                y = foot - f * storey
                if f:
                    frame[y - 1, x] = INDEX[sill if side < 0 else "9fb1b5" if look != 1 else "3a8790"]
                if 1 <= u <= 3 and dx < half - 1:
                    h = storey - 5
                    glow = ((seed * 7 + f * 5 + dx // 6 * 3 + (side > 0) * 11) % 13) == (t // 6 + seed) % 4
                    pane = "1f2a36" if f == 0 else "ecc09a" if glow else "3b4d5e" if side < 0 else "2c3b4a"
                    frame[y - 3 - h : y - (3 if f else 0), x] = INDEX[pane]
            frame[foot - tall - 1 : foot - tall + 1, x] = INDEX["fbfbf4" if side < 0 else "d6dfdb"]
    frame[base - tall + 1 : base, cx] = INDEX[shade]
    top, peak = base - tall - 1, half // 2 + (3 if half > 14 else 2)
    e, back = half + 1, top - half
    ridge = (cx, top - half // 2 - peak)
    poly(frame, [(cx, back), (cx - e, top - half // 2), ridge], roof)
    poly(frame, [(cx - e, top - half // 2), (cx - 1, top), ridge], roof)
    poly(frame, [(cx + e, top - half // 2), (cx, top), ridge], roof_dark)
    if crown:
        x, y = ridge
        rect(frame, x, y - 15, 1, 16, "2c3b4a")
        for i in range(11):
            lift = round(1.3 * math.sin(math.tau * (t / FRAMES * 2 - i * 0.1)) * i / 10)
            rect(frame, x + 1 + i, y - 15 + lift, 1, 4, "2f769f")
            rect(frame, x + 1 + i, y - 11 + lift, 1, 3, "c9665f")
        y -= 15
    else:
        y = ridge[1]
    return y


def contributions(days, t, phone=False):
    months = by_month(days)
    total, active = sum(days.values()), sum(v > 0 for v in days.values())
    run = best = 0
    for date in sorted(days):
        run = run + 1 if days[date] else 0
        best = max(best, run)
    peak = max(days, key=days.get)
    peak_day = dt.date.fromisoformat(peak)
    W, H = (320, 430) if phone else (640, 330)
    sky, ink, soft = "eef2ec", "1f2a36", "4e6373"
    frame = blank(W, H, sky)
    m = 14 if phone else 24
    prompt(frame, m, m, "./contributions.sh", ink, soft, t)
    text(frame, m - 2, m + 27, f"{total:,}", "245a80", HUGE)
    text(frame, m, m + 85, "contributions in the last year", ink)
    facts = [
        (f"{active}", "active days"),
        (f"{best}", "days, best streak"),
        (f"{days[peak]}", f"on {peak_day:%b} {peak_day.day}, my busiest"),
    ]
    x, y = (m, m + 110) if phone else (260, m + 31)
    for figure, label in facts:
        text(frame, x, y, figure, "a8474a", HEAD)
        if phone:
            text(frame, m + 58, y + 8, label, ink)
            y += 27
        else:
            text(frame, x + 1, y + 28, label, ink)
            x += max(width(figure, HEAD), width(label)) + 22

    # the street: thirteen lots, one floor per active day
    ground = H - 44
    for i in range(H - ground + 22):
        rect(frame, 0, ground - 22 + i, W, 1, "bccac9" if i < 34 else "4c93b4")
    rect(frame, 0, ground + 12, W, 2, "fbfbf4")
    rect(frame, 0, ground + 14, W, 5, "82979f")
    for i in range(26 if phone else 52):  # light on the water
        a, b = (i * 97) % W, ground + 21 + (i * 37) % 22
        rect(frame, a, b, 2 + round(3 * (0.5 + 0.5 * math.sin(math.tau * (t / FRAMES + i * 0.23)))), 1, "7db4c8")
    pitch = (W - 2 * (m - 6)) / len(months)
    half = int(pitch / 2) - (1 if phone else 5)
    most = max(1, max(item[1] for item in months))
    room = (ground - (m + 200)) if phone else 138
    storey = max(5, min(10, room // most))
    for i, (name, floors, count) in enumerate(months):
        cx = round(m - 6 + pitch * (i + 0.5))
        if floors:
            y = building(frame, cx, ground, half, floors, storey, i % len(LOOKS), i, t, floors == most)
            number(frame, cx, y - 14, f"{count:,}", ink)
        else:  # a quiet month is an empty lot with a tree
            for dy in range(-half // 2, half // 2 + 1):
                w = half - 2 * abs(dy)
                rect(frame, cx - w, ground - half // 2 + dy, 2 * w, 1, "8fbd92")
            rect(frame, cx, ground - half // 2 - 9, 2, 9, "6b5f59")
            for r, dy, c in ((6, -13, "477f64"), (5, -15, "65a07a"), (3, -17, "8fbd92")):
                for yy in range(-r, r + 1):
                    w = round((r * r - yy * yy) ** 0.5)
                    rect(frame, cx + 1 - w, ground - half // 2 + dy + yy, 2 * w, 1, c)
        if not phone or i % 2 == 0 or i == len(months) - 1:
            text(frame, cx, ground + 1, name, ink, align="center")
    note = "Each floor is a day I contributed."
    text(frame, W - m, m, note, soft, align="right") if not phone else text(frame, m, H - 16, note, "fbfbf4")
    return frame


if __name__ == "__main__":
    import sys

    days = json.loads((ART.parent / "data" / "contributions.json").read_text())["days"]
    pal = np.array(PALETTE, np.uint8)
    for size in (False, True):
        Image.fromarray(pal[contributions(days, 3, size)]).save(f"{sys.argv[1]}/contrib-{'phone' if size else 'desk'}.png")
