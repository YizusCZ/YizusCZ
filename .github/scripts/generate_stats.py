#!/usr/bin/env python3
"""Fetch GitHub metrics via GraphQL API and emit cohesive dark/light SVG stats cards.

Zero external dependencies (Python stdlib only).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FONT_SANS = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'JetBrains Mono', Menlo, Consolas, 'Liberation Mono', monospace"

EXCLUDE_LANGS = {"Jupyter Notebook", "HTML", "TeX", "MDX"}

THEMES = {
    "dark": {
        "card": "#11161f",
        "card_alt": "#151b26",
        "border": "#222b38",
        "text": "#eef2f6",
        "text_sub": "#9aa6b8",
        "text_muted": "#68768a",
        "accent": "#38bdf8",
        "accent_2": "#818cf8",
        "ok": "#34d399",
        "bar_bg": "#1b2432",
        "divider": "#1f2937",
    },
    "light": {
        "card": "#f8fafc",
        "card_alt": "#ffffff",
        "border": "#dbe2ea",
        "text": "#0f172a",
        "text_sub": "#475569",
        "text_muted": "#64748b",
        "accent": "#0284c7",
        "accent_2": "#4f46e5",
        "ok": "#059669",
        "bar_bg": "#e2e8f0",
        "divider": "#e2e8f0",
    },
}

QUERY = """
query($login:String!) {
  user(login:$login) {
    login
    createdAt
    followers { totalCount }
    repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_github(login: str, token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "YizusCZ-Profile-Stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_metrics(data: dict) -> dict:
    user = data["data"]["user"]
    repos = user["repositories"]["nodes"]
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]

    total_stars = sum(r["stargazerCount"] for r in repos)
    total_forks = sum(r["forkCount"] for r in repos)
    original_repos = user["repositories"]["totalCount"]
    followers = user["followers"]["totalCount"]
    created_year = user["createdAt"][:4]
    contribs_1y = cal["totalContributions"]
    prs_1y = cc["totalPullRequestContributions"]

    active_days = sum(
        1
        for week in cal["weeks"]
        for day in week["contributionDays"]
        if day["contributionCount"] > 0
    )

    lang_bytes: dict[str, list] = {}
    all_lang_names: set[str] = set()
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#64748b"
            all_lang_names.add(name)
            if name in EXCLUDE_LANGS:
                continue
            if name not in lang_bytes:
                lang_bytes[name] = [0, color]
            lang_bytes[name][0] += edge["size"]

    total_bytes = sum(v[0] for v in lang_bytes.values()) or 1
    ranked = sorted(lang_bytes.items(), key=lambda kv: -kv[1][0])
    top_langs = [
        {"name": name, "pct": size / total_bytes * 100.0, "color": color}
        for name, (size, color) in ranked[:7]
    ]
    other_bytes = sum(size for _, (size, _) in ranked[7:])
    if other_bytes > 0:
        top_langs.append(
            {"name": "Other", "pct": other_bytes / total_bytes * 100.0, "color": "#64748b"}
        )

    return {
        "login": user["login"],
        "original_repos": original_repos,
        "stars": total_stars,
        "forks": total_forks,
        "followers": followers,
        "created_year": created_year,
        "contribs_1y": contribs_1y,
        "prs_1y": prs_1y,
        "active_days": active_days,
        "lang_count": len(all_lang_names),
        "top_langs": top_langs,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def render_svg(m: dict, mode: str) -> str:
    t = THEMES[mode]
    w, h = 1200, 224

    # Left panel: Code Language Breakdown
    left_w = 668
    bar_x, bar_y, bar_w, bar_h = 30, 76, left_w - 60, 12

    # Stacked bar segments inside rounded clip
    segs = []
    cx = bar_x
    for idx, lang in enumerate(m["top_langs"]):
        seg_w = max(2.0, bar_w * (lang["pct"] / 100.0))
        if idx == len(m["top_langs"]) - 1:
            seg_w = max(0.0, (bar_x + bar_w) - cx)
        segs.append(
            f'<rect x="{cx:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{lang["color"]}"/>'
        )
        cx += seg_w

    # 2-column language legend
    legend = []
    col_w = bar_w / 2
    for idx, lang in enumerate(m["top_langs"][:8]):
        col = idx % 2
        row = idx // 2
        lx = bar_x + col * col_w
        ly = 116 + row * 24
        pct_str = f'{lang["pct"]:.1f}%'
        pct_x = (lx + col_w - 22) if col == 0 else (bar_x + bar_w)
        legend.append(
            f'<circle cx="{lx + 5:.1f}" cy="{ly - 4:.1f}" r="4.2" fill="{lang["color"]}"/>'
            f'<text x="{lx + 17:.1f}" y="{ly}" fill="{t["text"]}" font-family="{FONT_SANS}" font-size="13" font-weight="600">{esc(lang["name"])}</text>'
            f'<text x="{pct_x:.1f}" y="{ly}" text-anchor="end" fill="{t["text_muted"]}" font-family="{FONT_MONO}" font-size="12">{pct_str}</text>'
        )

    # Right panel: Compact 2x2 Engineering Snapshot
    rx = left_w + 20
    rw = w - rx
    tiles = [
        ("ORIGINAL REPOS", str(m["original_repos"]), f"since {m['created_year']}", t["accent"]),
        ("LANGUAGES", str(m["lang_count"]), "across public repos", t["accent_2"]),
        ("FOLLOWERS", str(m["followers"]), f"★ {m['stars']} stars · {m['forks']} forks", t["ok"]),
        ("CONTRIBUTIONS", str(m["contribs_1y"]), f"{m['active_days']} active days (1y)", t["accent"]),
    ]
    tile_els = []
    tg = 14
    tw = (rw - 48 - tg) / 2
    th = 66
    for idx, (label, val, sub, col) in enumerate(tiles):
        c = idx % 2
        r = idx // 2
        tx = 24 + c * (tw + tg)
        ty = 56 + r * (th + tg)
        tile_els.append(
            f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tw:.1f}" height="{th}" rx="10" fill="{t["card_alt"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<rect x="{tx:.1f}" y="{ty + 18:.1f}" width="2.5" height="30" rx="1.2" fill="{col}" opacity="0.85"/>'
            f'<text x="{tx + 14:.1f}" y="{ty + 21:.1f}" fill="{t["text_muted"]}" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="0.08em">{esc(label)}</text>'
            f'<text x="{tx + 14:.1f}" y="{ty + 46:.1f}" fill="{t["text"]}" font-family="{FONT_SANS}" font-size="22" font-weight="800">{esc(val)}</text>'
            f'<text x="{tx + tw - 12:.1f}" y="{ty + 45:.1f}" text-anchor="end" fill="{t["text_muted"]}" font-family="{FONT_MONO}" font-size="10.2">{esc(sub)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
  <defs>
    <clipPath id="lang-bar-{mode}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6"/>
    </clipPath>
  </defs>

  <!-- Left panel: Languages -->
  <rect x="0.5" y="0.5" width="{left_w - 1}" height="{h - 1}" rx="16" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="30" y="26" width="3" height="14" rx="1.5" fill="{t['accent']}"/>
  <text x="41" y="37" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="0.09em">CODEBASE LANGUAGES</text>
  <text x="{left_w - 30}" y="37" text-anchor="end" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="10.5">source bytes · excl. notebooks</text>

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="{t['bar_bg']}"/>
  <g clip-path="url(#lang-bar-{mode})">
    {''.join(segs)}
  </g>
  {''.join(legend)}

  <!-- Right panel: Snapshot -->
  <g transform="translate({rx}, 0)">
    <rect x="0.5" y="0.5" width="{rw - 1}" height="{h - 1}" rx="16" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
    <rect x="24" y="26" width="3" height="14" rx="1.5" fill="{t['accent_2']}"/>
    <text x="35" y="37" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="0.09em">GITHUB SNAPSHOT</text>
    <text x="{rw - 24}" y="37" text-anchor="end" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="10.5">updated {esc(m['updated'])}</text>
    {''.join(tile_els)}
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "YizusCZ"))
    parser.add_argument("--out", default="dist")
    parser.add_argument("--input", help="Optional path to a pre-fetched GraphQL JSON file")
    args = parser.parse_args()

    if args.input:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN environment variable is required when --input is omitted")
        data = fetch_github(args.login, token)

    metrics = compute_metrics(data)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        (out_dir / f"stats-{mode}.svg").write_text(render_svg(metrics, mode), encoding="utf-8")
    print(f"Generated stats SVGs in {out_dir}: {metrics['original_repos']} repos, {metrics['stars']} stars, {metrics['contribs_1y']} contribs")


if __name__ == "__main__":
    main()
