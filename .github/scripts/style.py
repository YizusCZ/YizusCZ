"""Shared palette and font embedding for the profile SVGs.

One face only: JetBrains Mono Nerd Font Mono (the same font as my terminal),
subset to the characters each SVG uses and embedded as base64 WOFF2.
JetBrains Mono is OFL; the Nerd Fonts patch is MIT.
"""
from __future__ import annotations

import base64
import logging
import html
import io
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

logging.getLogger("fontTools.subset").setLevel(logging.ERROR)

FONTS_DIR = Path(__file__).resolve().parents[1] / "fonts"
FACES = {400: "JetBrainsMonoNerdFontMono-Regular.ttf", 700: "JetBrainsMonoNerdFontMono-Bold.ttf"}
FAMILY = "YzMono, 'JetBrainsMono Nerd Font Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
ADVANCE = 0.6  # every glyph is 600/1000 em wide

THEMES = {
    "dark": {
        "bg": "#0e130f",
        "border": "#253127",
        "fg": "#dbe6d4",
        "green": "#aed18d",
        "dim": "#738a6c",
        "faint": "#3c4b3d",
        "accent": "#fab1da",
    },
    "light": {
        "bg": "#f5f8f2",
        "border": "#d3dfcc",
        "fg": "#1f2b1d",
        "green": "#3b7424",
        "dim": "#5f7559",
        "faint": "#b9c8b2",
        "accent": "#b3306f",
    },
}

# My kitty palette (matugen), shown as the color strip under fastfetch.
TERM_COLORS = [
    "#3b3236", "#ffb1bf", "#aed18d", "#d8c770", "#c3c0ff", "#e5b6f2", "#8bd0f0", "#d3c2c9",
    "#9c8d93", "#ffb1bf", "#aed18d", "#d8c770", "#c3c0ff", "#e5b6f2", "#8bd0f0", "#eddfe4",
]


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def width(text: str, size: float) -> float:
    return len(text) * size * ADVANCE


class Fonts:
    def __init__(self) -> None:
        self.used: dict[int, set[str]] = {}

    def use(self, text: str, weight: int = 400) -> str:
        self.used.setdefault(weight, set()).update(text)
        return text

    def css(self) -> str:
        rules = []
        for weight, chars in sorted(self.used.items()):
            font = TTFont(FONTS_DIR / FACES[weight])
            opts = Options()
            opts.flavor = "woff2"
            opts.name_IDs = []
            opts.layout_features = []
            opts.notdef_outline = True
            sub = Subsetter(options=opts)
            sub.populate(text="".join(chars) + " ")
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            data = base64.b64encode(buf.getvalue()).decode("ascii")
            rules.append(
                f"@font-face{{font-family:'YzMono';font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2');}}"
            )
        return "".join(rules) + f"text{{font-family:{FAMILY};white-space:pre}}"


def svg_doc(w: int, h: int, body: str, fonts: Fonts, title: str, extra_css: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title, quote=True)}">\n'
        f"<title>{esc(title)}</title>\n"
        f"<style>{fonts.css()}{extra_css}</style>\n{body}\n</svg>\n"
    )
