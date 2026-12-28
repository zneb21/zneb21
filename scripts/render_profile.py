"""Paint a year of contributions onto the page. Everything else on it is prerendered (see art/source).

python scripts/render_profile.py            fetch contributions, then paint
python scripts/render_profile.py --offline  paint from data/contributions.json
"""

import collections
import json
import os
import sys
import urllib.request
from pathlib import Path

import panels

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "contributions.json"
PAGE = ROOT / "assets" / "page"
USER = os.environ.get("GH_PROFILE_USER", "zneb21")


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


def main():
    if "--offline" in sys.argv:
        days = json.loads(DATA.read_text(encoding="utf-8"))["days"]
    else:
        days = fetch()
        DATA.parent.mkdir(exist_ok=True)
        summary = {"username": USER, "total": sum(days.values()), "longest_streak": panels.longest_streak(days), "days": days}
        DATA.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n")
    PAGE.mkdir(parents=True, exist_ok=True)
    base = panels.load_street(ROOT / "art" / "street.gif")
    for name, phone in (("", False), ("-phone", True)):
        save(f"street{name}", [panels.street(frame, days, t, phone) for t, frame in enumerate(base)])
        save(f"contributions{name}", [panels.contributions(days, t, phone) for t in range(panels.FRAMES)])


def save(name, frames):
    path = PAGE / f"{name}.gif"
    panels.save_gif(frames, path)
    print(f"{path.name} {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
