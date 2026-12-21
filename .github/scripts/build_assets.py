#!/usr/bin/env python3
"""Build the static profile assets.

    python3 .github/scripts/build_assets.py            # typing headers + stack
    python3 .github/scripts/build_assets.py --fetch    # also refresh icon sources

Icon sources are cached in .github/icon-cache so normal builds work offline:
brand tiles come from skillicons.dev (MIT) and logos missing there from
Simple Icons (CC0).
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import THEMES, Fonts, esc, svg_doc, width  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
CACHE = ROOT / ".github" / "icon-cache"

# ---------------------------------------------------------------- typing headers

PROMPT = "❯ "

# file stem -> (text, font size, svg height)
TYPED = {
    "typing": ("Hi there, I'm Yizus (Jesus)", 34, 64),
    "cmd-whoami": ("whoami", 20, 40),
    "cmd-fastfetch": ("fastfetch", 20, 40),
    "cmd-projects": ("ls ~/projects --featured", 20, 40),
    "cmd-stack": ("tree ~/stack", 20, 40),
    "cmd-activity": ("git log --all --oneline", 20, 40),
}


def typing_svg(text: str, size: int, h: int, mode: str) -> str:
    """Type the text, hold, erase, repeat. Pure SMIL so it runs inside <img>."""
    t = THEMES[mode]
    f = Fonts()
    w = 1000
    base = round(h * 0.69)
    cw = size * 0.6
    x0 = width(PROMPT, size)

    n = len(text)
    steps: list[tuple[float, int]] = []
    clock = 0.0
    for k in range(n + 1):
        steps.append((clock, k))
        clock += 0.085
    clock += 4.0 if n < 20 else 3.2
    for k in range(n - 1, -1, -1):
        steps.append((clock, k))
        clock += 0.03
    total = clock + 0.9
    key_times = ";".join(f"{s / total:.4f}" for s, _ in steps)
    widths = ";".join(f"{k * cw:.1f}" for _, k in steps)
    xs = ";".join(f"{x0 + k * cw + 2:.1f}" for _, k in steps)
    anim = f'dur="{total:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{key_times}"'
    weight = 700 if size >= 30 else 400
    color = t["green"]

    f.use(PROMPT)
    f.use(text, weight)
    body = f"""<defs><clipPath id="type"><rect x="{x0}" y="0" width="0" height="{h}">
<animate attributeName="width" values="{widths}" {anim}/></rect></clipPath></defs>
<text x="0" y="{base}" font-size="{size}" fill="{t['dim']}">{esc(PROMPT)}</text>
<text x="{x0}" y="{base}" font-size="{size}" font-weight="{weight}" fill="{color}" clip-path="url(#type)">{esc(text)}</text>
<rect x="{x0 + 2}" y="{base - size * 0.78:.1f}" width="{cw * 0.55:.1f}" height="{size * 0.95:.1f}" fill="{color}">
<animate attributeName="x" values="{xs}" {anim}/>
<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>"""
    return svg_doc(w, h, body, f, f"$ {text}")


# ---------------------------------------------------------------- stack

# ("sk:<id>") = skillicons tile; ("si:<slug>", dark color, light color) = Simple Icons logo on a tile.
STACK = [
    ("languages", ["sk:rust", "sk:ts", "sk:py", "sk:kotlin", "sk:js", "sk:cpp", "sk:c", "sk:cs", "sk:java", "sk:php", "sk:bash"]),
    ("security/networks", [("si:wireshark", "#4fa3d6", "#1679A7"), ("si:pfsense", "#ffffff", "#212121"),
                           ("si:wireguard", "#e8545a", "#88171A"), "sk:linux", "sk:arch"]),
    ("systems/realtime", [("si:ros", "#ffffff", "#22314E"), ("si:webrtc", "#ffffff", "#333333"),
                          ("si:onnx", "#ffffff", "#005CED"), "sk:docker", "sk:nginx"]),
    ("mobile", ["sk:react", ("si:expo", "#ffffff", "#000020"), "sk:androidstudio"]),
    ("frontend", ["sk:html", "sk:css", "sk:tailwind", "sk:astro", "sk:vite", "sk:bootstrap"]),
    ("backend/data", ["sk:nodejs", "sk:express", "sk:supabase", "sk:postgres", "sk:mysql", "sk:sqlite"]),
    ("ai/ml", ["sk:tensorflow", ("si:keras", "#ff4d4d", "#D00000"), ("si:ultralytics", "#ffffff", "#111F68"),
               ("si:jupyter", "#F37626", "#F37626")]),
    ("tools", ["sk:git", "sk:github", "sk:githubactions", "sk:vercel"]),
]

TILE_BG = {"dark": "#242938", "light": "#F4F2ED"}  # skillicons tile colors


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-build"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8")


def fetch_icons() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for _, items in STACK:
        for item in items:
            key = item if isinstance(item, str) else item[0]
            src, name = key.split(":")
            if src == "sk":
                for mode in ("dark", "light"):
                    (CACHE / f"sk-{name}-{mode}.svg").write_text(
                        _get(f"https://skillicons.dev/icons?i={name}&theme={mode}"), encoding="utf-8")
            else:
                (CACHE / f"si-{name}.svg").write_text(
                    _get(f"https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/{name}.svg"), encoding="utf-8")
    print(f"Icon sources cached in {CACHE}")


def _scope_ids(svg: str, prefix: str) -> str:
    svg = re.sub(r'id="([^"]+)"', lambda m: f'id="{prefix}{m.group(1)}"', svg)
    svg = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{prefix}{m.group(1)})", svg)
    return re.sub(r'href="#([^"]+)"', lambda m: f'href="#{prefix}{m.group(1)}"', svg)


def tile(item, mode: str, x: float, y: float, size: float, uid: str) -> str:
    if isinstance(item, str):
        name = item.split(":")[1]
        raw = (CACHE / f"sk-{name}-{mode}.svg").read_text(encoding="utf-8")
        inner = re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S).group(1)
        vb = re.search(r'viewBox="([^"]+)"', raw).group(1)
        return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{vb}">{_scope_ids(inner, uid)}</svg>'
    key, dark, light = item
    name = key.split(":")[1]
    raw = (CACHE / f"si-{name}.svg").read_text(encoding="utf-8")
    path = re.search(r'<path d="([^"]+)"', raw).group(1)
    color = dark if mode == "dark" else light
    return (
        f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 256 256">'
        f'<rect width="256" height="256" rx="60" fill="{TILE_BG[mode]}"/>'
        f'<g transform="translate(56 56) scale(6)"><path d="{path}" fill="{color}"/></g></svg>'
    )


def stack_svg(mode: str) -> str:
    t = THEMES[mode]
    f = Fonts()
    size, gap, row_h, label_w = 44, 9, 60, 250
    out = []
    root = "~/stack"
    f.use(root, 700)
    out.append(f'<text x="0" y="22" font-size="16" font-weight="700" fill="{t["green"]}">{root}</text>')
    y0 = 40
    for r, (label, items) in enumerate(STACK):
        y = y0 + r * row_h
        branch = "└── " if r == len(STACK) - 1 else "├── "
        f.use(branch)
        f.use(label)
        out.append(
            f'<text x="0" y="{y + size / 2 + 6:.1f}" font-size="16">'
            f'<tspan fill="{t["faint"]}">{branch}</tspan><tspan fill="{t["fg"]}">{esc(label)}</tspan></text>'
        )
        if r < len(STACK) - 1:  # vertical guide through the gap to the next row
            out.append(f'<line x1="5" y1="{y + size / 2 + 12:.1f}" x2="5" y2="{y + row_h + size / 2 - 8:.1f}" '
                       f'stroke="{t["faint"]}" stroke-width="1.4"/>')
        for i, item in enumerate(items):
            out.append(tile(item, mode, label_w + i * (size + gap), y, size, f"r{r}i{i}"))
    w = label_w + max(len(i) for _, i in STACK) * (size + gap)
    h = y0 + len(STACK) * row_h - (row_h - size) + 4
    title = "Stack. " + ". ".join(f"{label}: " + ", ".join(
        (i if isinstance(i, str) else i[0]).split(":")[1] for i in items) for label, items in STACK)
    return svg_doc(w, h, "\n".join(out), f, title)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true", help="refresh icon sources from the network")
    args = ap.parse_args()
    if args.fetch:
        fetch_icons()
    for mode in ("dark", "light"):
        for stem, (text, size, h) in TYPED.items():
            (ASSETS / f"{stem}-{mode}.svg").write_text(typing_svg(text, size, h, mode), encoding="utf-8")
        (ASSETS / f"stack-{mode}.svg").write_text(stack_svg(mode), encoding="utf-8")
    print(f"Built {len(TYPED)} typing headers and the stack tree (dark + light) in {ASSETS}")


if __name__ == "__main__":
    main()
