#!/usr/bin/env python3
"""Build the static profile assets.

    python3 .github/scripts/build_assets.py           # typing header + ASCII logo
    python3 .github/scripts/build_assets.py --icons   # also refresh stack icons

The ASCII logo is written to .github/ascii.txt; generate_card.py reads it, so
the workflow does not need Pillow. Rebuilding the ASCII needs Pillow locally.
"""
from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import THEMES, Fonts, esc, svg_doc, width  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
LOGO = ROOT / ".github" / "logo.png"
ASCII_OUT = ROOT / ".github" / "ascii.txt"

GREETING = "Hi there, I'm Yizus (Jesus)"
PROMPT = "❯ "

# ---------------------------------------------------------------- typing header


def typing_svg(mode: str) -> str:
    t = THEMES[mode]
    f = Fonts()
    size, w, h, base = 34, 1000, 64, 44
    cw = size * 0.6
    x0 = width(PROMPT, size)

    # Timeline: type, hold, erase, short pause, repeat.
    n = len(GREETING)
    steps: list[tuple[float, int]] = []
    clock = 0.0
    for k in range(n + 1):
        steps.append((clock, k))
        clock += 0.085
    clock += 3.2
    for k in range(n - 1, -1, -1):
        steps.append((clock, k))
        clock += 0.03
    total = clock + 0.9
    key_times = ";".join(f"{s / total:.4f}" for s, _ in steps)
    widths = ";".join(f"{k * cw:.1f}" for _, k in steps)
    xs = ";".join(f"{x0 + k * cw + 2:.1f}" for _, k in steps)
    anim = f'dur="{total:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{key_times}"'

    f.use(PROMPT)
    f.use(GREETING, 700)
    body = f"""<defs><clipPath id="type"><rect x="{x0}" y="0" width="0" height="{h}">
<animate attributeName="width" values="{widths}" {anim}/></rect></clipPath></defs>
<text x="0" y="{base}" font-size="{size}" fill="{t['dim']}">{esc(PROMPT)}</text>
<text x="{x0}" y="{base}" font-size="{size}" font-weight="700" fill="{t['green']}" clip-path="url(#type)">{esc(GREETING)}</text>
<rect x="{x0 + 2}" y="{base - size * 0.78:.1f}" width="{cw * 0.55:.1f}" height="{size * 0.95:.1f}" fill="{t['green']}">
<animate attributeName="x" values="{xs}" {anim}/>
<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>"""
    return svg_doc(w, h, body, f, GREETING)


# ---------------------------------------------------------------- ascii logo

RAMP = " .:-=+*#%@"


def build_ascii(cols: int = 66, floor: int = 70) -> None:
    """Luminance ASCII of the fastfetch logo; the dark background drops to spaces."""
    from PIL import Image

    img = Image.open(LOGO).convert("L")
    # Terminal cells are about twice as tall as they are wide.
    rows = round(cols * img.height / img.width * 0.5)
    img = img.resize((cols, rows), Image.LANCZOS)
    px = img.load()
    lines = []
    for y in range(rows):
        if y < 3 or y >= rows - 3:  # corners of the source image are background clutter
            lines.append("")
            continue
        line = "".join(
            RAMP[min(len(RAMP) - 1, px[x, y] * len(RAMP) // 256)] if px[x, y] > floor and x >= 4 else " "
            for x in range(cols)
        )
        lines.append(line.rstrip())
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    ASCII_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ASCII logo {cols}x{len(lines)} -> {ASCII_OUT}")


# ---------------------------------------------------------------- icons

# Brand icons from skillicons.dev (MIT), stored in the repo.
ICON_GROUPS = {
    "languages": "rust,ts,py,kotlin,js,php,c,cpp,cs,java,bash",
    "frontend": "react,androidstudio,html,css,tailwind,astro,vite,bootstrap",
    "backend": "nodejs,express,supabase,postgres,mysql,sqlite,tensorflow",
    "ops": "linux,arch,docker,nginx,git,github,githubactions,vercel",
}


def fetch_icons() -> None:
    out = ASSETS / "icons"
    out.mkdir(parents=True, exist_ok=True)
    for group, ids in ICON_GROUPS.items():
        for mode in ("dark", "light"):
            url = f"https://skillicons.dev/icons?i={ids}&theme={mode}&perline=15"
            req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-build"})
            with urllib.request.urlopen(req, timeout=20) as r:
                (out / f"{group}-{mode}.svg").write_bytes(r.read())
    print(f"Fetched {len(ICON_GROUPS) * 2} icon strips into {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--icons", action="store_true", help="refresh icon strips from skillicons.dev")
    args = ap.parse_args()

    if args.icons:
        fetch_icons()
    build_ascii()
    for mode in ("dark", "light"):
        (ASSETS / f"typing-{mode}.svg").write_text(typing_svg(mode), encoding="utf-8")
    print(f"Built typing header (dark + light) in {ASSETS}")


if __name__ == "__main__":
    main()
