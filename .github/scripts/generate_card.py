#!/usr/bin/env python3
"""Render the fastfetch-style summary card (card-dark.svg / card-light.svg).

The workflow runs it every 12 hours so the GitHub box stays current. Locally:
    GITHUB_TOKEN=$(gh auth token) python3 .github/scripts/generate_card.py --out dist
    python3 .github/scripts/generate_card.py --offline --out dist   # placeholder stats

Edit SYSTEM and ME below to change the static rows.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import TERM_COLORS, THEMES, Fonts, esc, svg_doc  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASCII = ROOT / ".github" / "ascii.txt"

USER, HOST = "yizus", "cachyos"

# (nerd font icon, key, value) — same layout as my fastfetch config.
SYSTEM = [
    ("\uf303", "os", "CachyOS x86_64"),
    ("\uf359", "wm", "Hyprland"),
    ("\uee41", "shell", "fish + starship"),
    ("\U000f011b", "term", "kitty · foot"),
    ("\ueac4", "editor", "Zed · VSCodium · nvim"),
]
ME = [
    ("\uf121", "code", "Rust · TypeScript · Python · Kotlin · C++"),
    ("\U000f05ca", "speaks", "Spanish · English"),
    ("\U000f0498", "focus", "security · networks · systems · audio · ML"),
    ("\uf001", "now", "QuartzPlayer, stem mixing in Rust"),
    ("\uf004", "motto", "love/hate with code & life :3"),
]

EXCLUDE_LANGS = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "TeX", "MDX", "Dockerfile", "Makefile", "Batchfile"}

QUERY = """
query($login:String!) {
  user(login:$login) {
    followers { totalCount }
    repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 12, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection { contributionCalendar { totalContributions } }
  }
}
"""


def fetch(login: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-readme-card"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode())
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    u = data["data"]["user"]
    repos = u["repositories"]["nodes"]
    sizes: dict[str, int] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            if e["node"]["name"] not in EXCLUDE_LANGS:
                sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:3]
    return {
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": u["followers"]["totalCount"],
        "contribs": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "top": " · ".join(f"{n} {s * 100 / total:.0f}%" for n, s in top),
    }


# ---------------------------------------------------------------- render

W = 1000
PAD = 32
SIZE = 15          # info text
LINE = 23
CW = SIZE * 0.6
BOX = 56           # characters between the two vertical bars
KEY_W = 8


def render(stats: dict, mode: str) -> str:
    t = THEMES[mode]
    f = Fonts()
    out: list[str] = []

    def line(x: float, y: float, parts: list[tuple[str, str, int]], size: float = SIZE) -> None:
        spans = []
        for text, color, weight in parts:
            f.use(text, weight)
            wt = ' font-weight="700"' if weight == 700 else ""
            spans.append(f'<tspan fill="{color}"{wt}>{esc(text)}</tspan>')
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}">{"".join(spans)}</text>')

    # Command line at the top.
    line(PAD, PAD + 14, [("❯ ", t["dim"], 400), ("fastfetch", t["green"], 400)])

    # ASCII logo on the left.
    art = ASCII.read_text(encoding="utf-8").rstrip("\n").split("\n")
    a_size, a_line = 9.4, 11.6
    art_w = max(len(r) for r in art) * a_size * 0.6
    info_top = PAD + 62
    # Info column height: header + three boxes + color strip.
    info_h = LINE + 6 + (len(SYSTEM) + len(ME) + 3 + 6) * LINE + 3 * 8 + 28
    ay = info_top + (info_h - len(art) * a_line) / 2
    for i, row in enumerate(art):
        f.use(row)
        out.append(
            f'<text x="{PAD}" y="{ay + i * a_line:.1f}" font-size="{a_size}" fill="{t["green"]}" '
            f'fill-opacity="0.8">{esc(row)}</text>'
        )

    # Info column.
    x = PAD + art_w + 36
    y = info_top
    line(x, y, [(USER, t["green"], 700), ("@", t["dim"], 400), (HOST, t["accent"], 700)])
    y += LINE + 6

    def box(title: str, rows: list[tuple[str, str, str]]) -> None:
        nonlocal y
        top = f"╭─ {title} " + "─" * (BOX - len(title) - 3) + "╮"
        line(x, y, [(top[:3], t["faint"], 400), (title, t["dim"], 400), (top[3 + len(title):], t["faint"], 400)])
        y += LINE
        for icon, key, value in rows:
            body = f" {icon}  {key:<{KEY_W}}{value}"
            pad = BOX - len(body)
            if pad < 1:
                raise SystemExit(f"row too long for the box: {value!r}")
            line(x, y, [
                ("│", t["faint"], 400),
                (f" {icon}  ", t["green"], 400),
                (f"{key:<{KEY_W}}", t["green"], 400),
                (value + " " * pad, t["fg"], 400),
                ("│", t["faint"], 400),
            ])
            y += LINE
        line(x, y, [("╰" + "─" * BOX + "╯", t["faint"], 400)])
        y += LINE + 8

    box("system", SYSTEM)
    box("me", ME)
    box("github", [
        ("\uf401", "repos", f"{stats['repos']:<10}\uf005 stars  {stats['stars']}"),
        ("\uf417", "commits", f"{str(stats['contribs']) + ' (1y)':<10}\uf0c0 followers  {stats['followers']}"),
        ("\uf121", "top", stats["top"]),
    ])

    # Color strip, like the end of every fastfetch run.
    for i, c in enumerate(TERM_COLORS):
        row, col = divmod(i, 8)
        out.append(
            f'<rect x="{x + col * CW * 3:.1f}" y="{y - 12 + row * 14}" width="{CW * 3:.1f}" height="14" fill="{c}"/>'
        )
    y += 28

    h = int(max(y, ay + len(art) * a_line) + PAD - 6)
    frame = (
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="10" '
        f'fill="{t["bg"]}" stroke="{t["border"]}"/>'
    )
    title = (f"{USER}@{HOST}: " + "; ".join(f"{k} {v}" for _, k, v in SYSTEM + ME)
             + f"; {stats['repos']} repos, {stats['contribs']} contributions in the last year")
    return svg_doc(W, h, frame + "\n" + "\n".join(out), f, title)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "YizusCZ"))
    ap.add_argument("--out", default="dist")
    ap.add_argument("--offline", action="store_true", help="placeholder stats, no API call")
    args = ap.parse_args()

    if args.offline:
        stats = {"repos": 0, "stars": 0, "followers": 0, "contribs": 0, "top": "offline preview"}
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is required unless --offline is given")
        stats = fetch(args.login, token)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        (out / f"card-{mode}.svg").write_text(render(stats, mode), encoding="utf-8")
    print(f"card: {stats} -> {out}")


if __name__ == "__main__":
    main()
