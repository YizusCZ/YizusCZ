#!/usr/bin/env python3
"""Render the live profile SVGs: the fastfetch card and the git log.

The workflow runs it every 12 hours. Locally:
    GITHUB_TOKEN=$(gh auth token) python3 .github/scripts/generate_card.py --out dist

Edit ME and CONTACT below to change the static rows.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import TERM_COLORS, THEMES, Fonts, esc, svg_doc  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LOGO = ROOT / ".github" / "logo.jpg"

USER, HOST = "yizus", "github"

# (nerd font icon, key, value)
ME = [
    ("\U000f0498", "into", "cybersecurity · software development"),
    ("\uf121", "code", "Rust · TypeScript · Python · Kotlin · C++"),
    ("\U000f04fe", "learning", "pentesting · network hardening"),
    ("\uf001", "building", "QuartzPlayer, stem mixing in Rust"),
    ("\U000f05ca", "speaks", "Spanish · English"),
    ("\uf004", "motto", "love/hate with code & life :3"),
]
CONTACT = [
    ("\U000f01ee", "email", "eztermnajimi@gmail.com"),
    ("\uf0e1", "linkedin", "in/jesus-rafael-tapia-camargo-2100312a5"),
    ("\uf09b", "github", "github.com/YizusCZ"),
]

EXCLUDE_LANGS = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "TeX", "MDX", "Dockerfile", "Makefile", "Batchfile"}

QUERY = """
query($login:String!) {
  user(login:$login) {
    followers { totalCount }
    all: repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 12, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    recent: repositories(first: 9, privacy: PUBLIC, ownerAffiliations: OWNER,
                         orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name
        defaultBranchRef { target { ... on Commit {
          history(first: 6) { nodes { abbreviatedOid messageHeadline committedDate } }
        } } }
      }
    }
    contributionsCollection { contributionCalendar { totalContributions } }
  }
}
"""


def fetch(login: str, token: str) -> dict:
    """Profile stats plus recent commits (the profile repo itself is left out)."""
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
    repos = u["all"]["nodes"]
    sizes: dict[str, int] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            if e["node"]["name"] not in EXCLUDE_LANGS:
                sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:3]

    commits = []
    for repo in u["recent"]["nodes"]:
        ref = repo["defaultBranchRef"]
        if repo["name"].lower() == login.lower() or not ref or not ref["target"]:
            continue
        for c in ref["target"]["history"]["nodes"]:
            if c["messageHeadline"].lower().startswith("merge"):
                continue
            commits.append({"sha": c["abbreviatedOid"][:7], "repo": repo["name"],
                            "msg": c["messageHeadline"], "date": c["committedDate"]})
    commits.sort(key=lambda c: c["date"], reverse=True)

    return {
        "repos": u["all"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": u["followers"]["totalCount"],
        "contribs": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "top": " · ".join(f"{n} {s * 100 / total:.0f}%" for n, s in top),
        "commits": commits[:8],
    }


# ---------------------------------------------------------------- shared drawing

W = 1000
PAD = 32
SIZE = 15
LINE = 23
CW = SIZE * 0.6


class Canvas:
    def __init__(self, mode: str) -> None:
        self.t = THEMES[mode]
        self.f = Fonts()
        self.out: list[str] = []

    def line(self, x: float, y: float, parts: list[tuple[str, str, int]], size: float = SIZE,
             anchor: str = "start") -> None:
        spans = []
        for text, color, weight in parts:
            self.f.use(text, weight)
            wt = ' font-weight="700"' if weight == 700 else ""
            spans.append(f'<tspan fill="{color}"{wt}>{esc(text)}</tspan>')
        an = f' text-anchor="{anchor}"' if anchor != "start" else ""
        self.out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}"{an}>{"".join(spans)}</text>')

    def frame(self, h: int) -> str:
        return (f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="10" '
                f'fill="{self.t["bg"]}" stroke="{self.t["border"]}"/>')


# ---------------------------------------------------------------- fastfetch card

BOX = 60
KEY_W = 10


def render_card(stats: dict, mode: str) -> str:
    c = Canvas(mode)
    t = c.t
    img = 300
    x = PAD + img + 40
    y = PAD + 18

    c.line(x, y, [(USER, t["green"], 700), ("@", t["dim"], 400), (HOST, t["accent"], 700)])
    y += LINE + 4

    def box(title: str, rows: list[tuple[str, str, str]]) -> None:
        nonlocal y
        top = "─" * (BOX - len(title) - 3) + "╮"
        c.line(x, y, [("╭─ ", t["faint"], 400), (title, t["dim"], 400), (" " + top, t["faint"], 400)])
        y += LINE
        for icon, key, value in rows:
            body = f" {icon}  {key:<{KEY_W}}{value}"
            pad = BOX - len(body)
            if pad < 1:
                raise SystemExit(f"row too long for the box: {value!r}")
            c.line(x, y, [("│", t["faint"], 400), (f" {icon}  {key:<{KEY_W}}", t["green"], 400),
                          (value + " " * pad, t["fg"], 400), ("│", t["faint"], 400)])
            y += LINE
        c.line(x, y, [("╰" + "─" * BOX + "╯", t["faint"], 400)])
        y += LINE + 6

    box("me", ME)
    box("contact", CONTACT)
    box("github", [
        ("\uf401", "repos", f"{stats['repos']:<12}\uf005 stars  {stats['stars']}"),
        ("\uf417", "commits", f"{str(stats['contribs']) + ' (1y)':<12}\uf0c0 followers  {stats['followers']}"),
        ("\uf121", "top", stats["top"]),
    ])

    for i, col in enumerate(TERM_COLORS):
        row, k = divmod(i, 8)
        c.out.append(f'<rect x="{x + k * CW * 3:.1f}" y="{y - 12 + row * 14}" width="{CW * 3:.1f}" '
                     f'height="14" fill="{col}"/>')
    y += 22
    h = int(y + PAD - 10)

    # Logo on the left, vertically centred, the way kitty shows it in my fastfetch.
    data = base64.b64encode(LOGO.read_bytes()).decode("ascii")
    iy = (h - img) / 2
    c.out.insert(0, (
        f'<defs><clipPath id="logo"><rect x="{PAD}" y="{iy:.1f}" width="{img}" height="{img}" rx="12"/></clipPath></defs>'
        f'<image x="{PAD}" y="{iy:.1f}" width="{img}" height="{img}" clip-path="url(#logo)" '
        f'href="data:image/jpeg;base64,{data}" preserveAspectRatio="xMidYMid slice"/>'
        f'<rect x="{PAD + 0.5}" y="{iy + 0.5:.1f}" width="{img - 1}" height="{img - 1}" rx="12" fill="none" '
        f'stroke="{t["border"]}"/>'
    ))

    title = (f"{USER}@{HOST}: " + "; ".join(f"{k} {v}" for _, k, v in ME + CONTACT)
             + f"; {stats['repos']} public repos, {stats['contribs']} contributions in the last year")
    return svg_doc(W, h, c.frame(h) + "\n" + "\n".join(c.out), c.f, title)


# ---------------------------------------------------------------- git log

def ago(iso: str) -> str:
    then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    s = (datetime.now(timezone.utc) - then).total_seconds()
    for unit, secs in (("year", 31536000), ("month", 2592000), ("week", 604800), ("day", 86400), ("hour", 3600), ("minute", 60)):
        if s >= secs:
            n = int(s // secs)
            return f"{n} {unit}{'s' if n > 1 else ''} ago"
    return "just now"


def render_log(stats: dict, mode: str) -> str:
    c = Canvas(mode)
    t = c.t
    rows = stats["commits"] or [{"sha": "0000000", "repo": "-", "msg": "no public commits yet", "date": None}]
    repo_w = max(len(r["repo"]) for r in rows) + 2
    y = PAD + 14
    for r in rows:
        when = ago(r["date"]) if r["date"] else ""
        room = int((W - 2 * PAD) / CW) - 10 - repo_w - len(when) - 3
        msg = r["msg"] if len(r["msg"]) <= room else r["msg"][: room - 1] + "…"
        c.line(PAD, y, [("* ", t["green"], 400), (r["sha"] + " ", t["accent"], 400),
                        (f"{r['repo']:<{repo_w}}", t["green"], 400), (msg, t["fg"], 400)])
        c.line(W - PAD, y, [(when, t["dim"], 400)], anchor="end")
        y += LINE + 3
    h = int(y + PAD - 22)
    title = "Recent commits: " + "; ".join(f"{r['repo']}: {r['msg']}" for r in rows)
    return svg_doc(W, h, c.frame(h) + "\n" + "\n".join(c.out), c.f, title)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "YizusCZ"))
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required")
    stats = fetch(args.login, token)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        (out / f"card-{mode}.svg").write_text(render_card(stats, mode), encoding="utf-8")
        (out / f"log-{mode}.svg").write_text(render_log(stats, mode), encoding="utf-8")
    print(f"card + log: {stats['repos']} repos, {stats['contribs']} contributions, "
          f"{len(stats['commits'])} commits -> {out}")


if __name__ == "__main__":
    main()
