"""Paint a year of contributions onto the page.

The street is prerendered (art/street.gif). This script adds what changes: the totals on the
river wall, one lily pad per active day, and the contributions panel (panels.py).

    python scripts/render_profile.py            fetch contributions, then render
    python scripts/render_profile.py --offline  render from data/contributions.json
"""

import collections
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import GifImagePlugin, Image, ImageSequence

import panels

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "contributions.json"
OUT = ROOT / "assets" / "street"
PAGE = ROOT / "assets" / "page"
USER = os.environ.get("GH_PROFILE_USER", "zneb21")
SCALE = 2
FRAME_MS = 90

# (left, top, right, bottom) in street pixels. Row widths are exact percentages of 640.
TILES = {
    "roofs": (0, 0, 448, 140),
    "shuttlesense": (448, 0, 640, 140),
    "resq": (0, 140, 256, 300),
    "cafe-nahum": (256, 140, 480, 300),
    "lugarithm": (480, 140, 640, 300),
    "plaza": (0, 300, 384, 420),
    "claynotes": (384, 300, 640, 420),
    "river": (0, 420, 640, 620),
}

GLYPHS = {
    "A": "010 101 111 101 101",
    "B": "110 101 110 101 110",
    "C": "011 100 100 100 011",
    "D": "110 101 101 101 110",
    "E": "111 100 110 100 111",
    "H": "101 101 111 101 101",
    "I": "1 1 1 1 1",
    "K": "101 101 110 101 101",
    "N": "1001 1101 1011 1001 1001",
    "O": "010 101 101 101 010",
    "R": "110 101 110 101 101",
    "S": "011 100 010 001 110",
    "T": "111 010 010 010 010",
    "U": "101 101 101 101 111",
    "Y": "101 101 010 010 010",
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
}

PAD_SIZE = {1: (6, 3), 2: (9, 5), 3: (11, 6), 4: (14, 7)}
PAD_TONE = {1: ("65a07a", "477f64"), 2: ("65a07a", "8fbd92"), 3: ("8fbd92", "bcd6ae"), 4: ("8fbd92", "bcd6ae")}
LOTUS = ["...p...", ".p.w.p.", "pwwwwwp", ".pwywp.", "..ppp.."]
LOTUS_TONE = {"p": "c9aca2", "w": "fbfbf4", "y": "ecc09a"}


def api(path, payload=None):
    token = os.environ.get("GH_PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GH_PROFILE_TOKEN or GITHUB_TOKEN, or use --offline.")
    request = urllib.request.Request(
        "https://api.github.com/" + path,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if isinstance(body, dict) and body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body


def automated_commits():
    """Refresh commits the old workflow made under the profile owner's name, by day."""
    found, page = collections.Counter(), 1
    while True:
        commits = api(f"repos/{USER}/{USER}/commits?per_page=100&page={page}")
        for item in commits:
            by_owner = (item.get("author") or {}).get("login") == USER
            if by_owner and "refresh contribution" in item["commit"]["message"].lower():
                found[item["commit"]["author"]["date"][:10]] += 1
        if len(commits) < 100:
            return found
        page += 1


def fetch():
    query = "query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
    user = api("graphql", {"query": query, "variables": {"login": USER}})["data"]["user"]
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = {day["date"]: day["contributionCount"] for week in weeks for day in week["contributionDays"]}
    for date, count in automated_commits().items():
        if date in days:
            days[date] = max(0, days[date] - count)
    return days


def longest_streak(days):
    run = best = 0
    for date in sorted(days):
        run = run + 1 if days[date] else 0
        best = max(best, run)
    return best


class Painter:
    def __init__(self, palette, days, wall):
        self.index = {"%02x%02x%02x" % tuple(color): i for i, color in enumerate(palette)}
        self.days, self.wall = days, wall

    def put(self, frame, x, y, color):
        if 0 <= x < frame.shape[1] and 0 <= y < frame.shape[0]:
            frame[y, x] = self.index[color]

    def wall_text(self, frame, text, x, y, color, size=2):
        """Lettering that follows the wall: two pixels along, one pixel up."""
        start = x
        for char in text:
            rows = GLYPHS[char].split()
            for j, row in enumerate(rows):
                for i, bit in enumerate(row):
                    if bit == "0":
                        continue
                    for a in range(size):
                        for b in range(size):
                            px = x + i * size + a
                            py = y + j * size + b - (px - start) // 2
                            if 0 <= px < frame.shape[1] and 0 <= py < frame.shape[0] and self.wall[py, px]:
                                self.put(frame, px, py, color)
            x += (len(rows[0]) + 1) * size
        return x

    def lily_pads(self, frame, t, total_frames, x0=128, y0=574):
        """53 weeks along the river, 7 days across it. A bigger pad is a busier day."""
        dates = sorted(self.days)
        offset = (dt.date.fromisoformat(dates[0]).weekday() + 1) % 7
        active = sorted(count for count in self.days.values() if count)
        cuts = [active[int(len(active) * share)] for share in (0.4, 0.7, 0.88)] if active else []
        cells = [(*divmod(n + offset, 7), date) for n, date in enumerate(dates)]
        for week, day, date in sorted(cells, key=lambda c: (c[1] - c[0], c[1])):
            count = self.days[date]
            x, y = x0 + week * 7 + day * 12, y0 - round(week * 3.5) + day * 6
            if not count:
                self.put(frame, x, y, "7db4c8")
                self.put(frame, x + 1, y, "7db4c8")
                continue
            level = 1 + sum(count > cut for cut in cuts)
            if abs(y - TILES["river"][1]) > 7:  # tiles play out of step, so nothing moves on an edge
                y += math.sin(math.tau * (t / total_frames * 2 + week * 0.05 + day * 0.1)) > 0.7
            self.pad(frame, x, y, level)

    def pad(self, frame, x, y, level):
        w, h = PAD_SIZE[level]
        fill, rim = PAD_TONE[level]
        left, top = x - w // 2, y - h // 2
        shape = [[((i + 0.5 - w / 2) / (w / 2)) ** 2 + ((j + 0.5 - h / 2) / (h / 2)) ** 2 <= 1.02 for i in range(w)] for j in range(h)]
        cells = [(i, j) for j in range(h) for i in range(w) if shape[j][i]]
        for i, j in cells:
            self.put(frame, left + i + 1, top + j + 2, "2f769f")
        for i, j in cells:
            above = j > 0 and shape[j - 1][i]
            below = j < h - 1 and shape[j + 1][i]
            self.put(frame, left + i, top + j, rim if not above else fill if below else "477f64")
        if level > 1:
            for k in range(w // 2 - 1):
                self.put(frame, left + w - 1 - k, top + h // 2, "4c93b4" if k < 2 else "477f64")
            self.put(frame, left + w // 2 - 2, top + h // 2 - 1, "477f64")
            self.put(frame, left + w // 2 - 3, top + h // 2 + 1, "477f64")
        if level == 4:
            for j, row in enumerate(LOTUS):
                for i, cell in enumerate(row):
                    if cell != ".":
                        self.put(frame, left + w // 2 - 4 + i, top - 2 + j, LOTUS_TONE[cell])


def load_street():
    palette = json.loads((ROOT / "art" / "palette.json").read_text())
    lookup = {tuple(color): i for i, color in enumerate(palette)}
    frames = []
    for frame in ImageSequence.Iterator(Image.open(ROOT / "art" / "street.gif")):
        rgb = np.asarray(frame.convert("RGB"))
        colors, inverse = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
        ids = np.array([lookup[tuple(int(v) for v in color)] for color in colors], np.uint8)
        frames.append(ids[inverse].reshape(rgb.shape[:2]).copy())
    wall = np.asarray(Image.open(ROOT / "art" / "wall.png").convert("L")) > 127
    return palette, frames, wall


def save_gif(frames, palette, box, path, scale=SCALE):
    """Store each frame as only the pixels that changed, which keeps the files small."""
    left, top, right, bottom = box
    clear = len(palette)
    flat = [value for color in palette for value in color] + [0, 0, 0]
    images, previous = [], None
    for frame in frames:
        pixels = frame[top:bottom, left:right]
        delta = pixels if previous is None else np.where(pixels == previous, clear, pixels)
        previous = pixels
        image = Image.fromarray(np.kron(delta.astype(np.uint8), np.ones((scale, scale), np.uint8)))
        image = image.convert("P") if image.mode != "P" else image
        image.putpalette(flat)
        images.append(image)
    if "assets" in Path(path).parts:  # a still for visitors who ask for less motion
        images[0].copy().save(Path(path).with_suffix(".png"), optimize=True)
    with open(path, "wb") as file:
        for chunk in GifImagePlugin.getheader(images[0], info={"loop": 0, "duration": FRAME_MS, "background": 0})[0]:
            file.write(chunk)
        file.write(b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00")
        for number, image in enumerate(images):
            options = {"duration": FRAME_MS, "disposal": 1}
            if number:
                options["transparency"] = clear
            for chunk in GifImagePlugin.getdata(image, **options):
                file.write(chunk)
        file.write(b";")


def main():
    if "--offline" in sys.argv:
        days = json.loads(DATA.read_text(encoding="utf-8"))["days"]
    else:
        days = fetch()
        DATA.parent.mkdir(exist_ok=True)
        summary = {"username": USER, "total": sum(days.values()), "longest_streak": longest_streak(days), "days": days}
        DATA.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n")
    palette, frames, wall = load_street()
    painter = Painter(palette, days, wall)
    streak = longest_streak(days)
    for t, frame in enumerate(frames):
        end = painter.wall_text(frame, f"{sum(days.values()):,} CONTRIBUTIONS THIS YEAR", 174, 455, "245a80")
        x = (end + 20) // 2 * 2
        painter.wall_text(frame, f"BEST STREAK {streak} DAY{'S' * (streak != 1)}", x, 455 - (x - 174) // 2, "a8474a")
        painter.lily_pads(frame, t, len(frames))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, box in TILES.items():
        save_gif(frames, palette, box, OUT / f"{name}.gif")
        print(f"{name}.gif {(OUT / f'{name}.gif').stat().st_size // 1024} KB")
    PAGE.mkdir(parents=True, exist_ok=True)
    for name, phone in (("contributions", False), ("contributions-phone", True)):
        street = [panels.contributions(days, t, phone) for t in range(panels.FRAMES)]
        height, width = street[0].shape
        save_gif(street, palette, (0, 0, width, height), PAGE / f"{name}.gif")
        print(f"{name}.gif {(PAGE / f'{name}.gif').stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
