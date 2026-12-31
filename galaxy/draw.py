"""Draws galaxy.svg: one star per GitHub contribution, newest at the core.

Usage: GITHUB_TOKEN=... python galaxy/draw.py
Lettering outlines in glyphs.json come from Unbounded (SIL Open Font License).
"""
import datetime as dt
import json
import math
import os
import random
import re
import sys
import urllib.request
from pathlib import Path

LOGIN = "VanshajR"
FIRST_YEAR = 2021
W, H = 1200, 520
HERE = Path(__file__).parent
OUT = HERE.parent / "galaxy.svg"
GLYPHS = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))


def fetch_days(today):
    years = range(FIRST_YEAR, today.year + 1)
    parts = " ".join(
        f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{y}-12-31T23:59:59Z")'
        "{ contributionCalendar { weeks { contributionDays { date contributionCount } } } }"
        for y in years
    )
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": f'{{ user(login: "{LOGIN}") {{ {parts} }} }}'}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-galaxy"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    days = {}
    for year in body["data"]["user"].values():
        for week in year["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    return days


def text(s, x, y, size, fill, weight, end=False):
    glyphs = GLYPHS[str(weight)]
    k = size / 1000
    if end:
        x -= sum(glyphs[c][0] for c in s) * k
    out = []
    for c in s:
        width, path = glyphs[c]
        if path:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({k:g})" d="{path}"/>')
        x += width * k
    return f'<g fill="{fill}">{"".join(out)}</g>'


def draw(days, today):
    total = 0
    paths = {}
    for date, count in sorted(days.items()):
        ago = (today - dt.date.fromisoformat(date)).days
        if ago < 0:
            continue
        rng = random.Random(date)  # each day keeps its own pattern between runs
        for _ in range(count):
            total += 1
            r = 14 + 470 * (ago / 1500) ** 0.55 if ago else 10
            r = abs(rng.gauss(r, 10 + r * 0.10)) + 3
            a = 2.875 * math.log(r / 12 + 1) + math.pi * rng.randint(0, 1) + rng.gauss(0, 0.30)
            t = min(1, r / 420)
            if t < 0.16:
                colour = rng.choice(["#fff6e6", "#ffe0b0"])
            elif t < 0.45:
                colour = rng.choice(["#ffc266", "#ffab3d", "#ffe0b0"])
            else:
                colour = rng.choice(["#ff9100", "#e8702a", "#ffd9a0", "#b9c8ff"])
            size = rng.choice([1.8, 2.2, 2.6, 3.2, 4.4]) * (1.15 if t > 0.4 else 1)
            paths.setdefault((colour, round(size, 1)), []).append(f"M{r * math.cos(a):.0f} {r * math.sin(a):.0f}h0")

    label = f"Vanshaj Raghuvanshi. A galaxy with one star for each of {total:,} GitHub contributions, newest at the core."
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">',
        "<style>.s{animation:s 420s linear infinite}.t{animation:t 5s ease-in-out infinite}"
        "@keyframes s{to{transform:rotate(-360deg)}}@keyframes t{50%{opacity:.15}}"
        "@media(prefers-reduced-motion:reduce){.s,.t{animation:none}}</style>",
        '<defs><radialGradient id="g"><stop offset="0" stop-color="#fff1d6" stop-opacity=".95"/>'
        '<stop offset=".12" stop-color="#ffb14d" stop-opacity=".55"/><stop offset=".45" stop-color="#c4501a" stop-opacity=".2"/>'
        '<stop offset="1" stop-color="#7a2a10" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>',
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#120d14"/>',
    ]
    sky = random.Random(410)
    for i in range(150):
        twinkle = f' class="t" style="animation-delay:-{sky.uniform(0, 5):.1f}s"' if i % 5 == 0 else ""
        o.append(f'<circle cx="{sky.uniform(0, W):.0f}" cy="{sky.uniform(0, H):.0f}" r="{sky.choice([.6, .8, 1.2])}" fill="#cbbfd0" opacity=".6"{twinkle}/>')
    o.append('<g transform="translate(835 262) rotate(-17) scale(1 .42)"><circle r="430" fill="url(#g)"/><g class="s">')
    for (colour, size), pts in sorted(paths.items()):
        o.append(f'<path stroke="{colour}" stroke-width="{size}" stroke-linecap="round" d="{"".join(pts)}"/>')
    o += [
        "</g></g>",
        text("Vanshaj", 56, 112, 58, "#fff6e6", 700),
        text("Raghuvanshi", 56, 176, 58, "#fff6e6", 700),
        text("I build systems: AI agents,", 58, 400, 25, "#ffd9a0", 400),
        text("backends and full apps.", 58, 434, 25, "#ffd9a0", 400),
        text(f"{total:,} contributions, one star each. Newest at the core.", 1160, 490, 17, "#e3cdb8", 400, end=True),
        "</g></svg>",
    ]
    return total, "\n".join(o)


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    total, svg = draw(fetch_days(today), today)
    old = re.search(r"each of ([\d,]+) GitHub", OUT.read_text(encoding="utf-8")) if OUT.exists() else None
    # A sudden big drop means the API answered badly, so keep the picture we have.
    if total == 0 or (old and total < int(old[1].replace(",", "")) * 0.8):
        sys.exit(f"Got only {total} contributions; keeping the current galaxy")
    OUT.write_text(svg, encoding="utf-8", newline="\n")
    print(f"{total} stars")


if __name__ == "__main__":
    main()
