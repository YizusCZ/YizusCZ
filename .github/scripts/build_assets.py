#!/usr/bin/env python3
"""Generate cohesive dark/light SVG visual assets for the YizusCZ GitHub profile README."""

from __future__ import annotations

import html
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"

FONT_SANS = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'JetBrains Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "card": "#11161f",
        "card_alt": "#151b26",
        "pill": "#171f2c",
        "border": "#222b38",
        "border_soft": "#1b2330",
        "text": "#eef2f6",
        "text_sub": "#9aa6b8",
        "text_muted": "#68768a",
        "accent": "#38bdf8",
        "accent_2": "#818cf8",
        "accent_soft": "#38bdf822",
        "accent_2_soft": "#818cf820",
        "ok": "#34d399",
        "grid_dot": "#1e2736",
        "glow_1": "#38bdf8",
        "glow_2": "#6366f1",
        "glow_op": "0.14",
        "bar_bg": "#1a2230",
        "chip_text": "#dbe4ef",
        "divider": "#1f2937",
    },
    "light": {
        "bg": "#ffffff",
        "card": "#f8fafc",
        "card_alt": "#ffffff",
        "pill": "#eef2f7",
        "border": "#dbe2ea",
        "border_soft": "#e6ecf2",
        "text": "#0f172a",
        "text_sub": "#475569",
        "text_muted": "#64748b",
        "accent": "#0284c7",
        "accent_2": "#4f46e5",
        "accent_soft": "#0284c716",
        "accent_2_soft": "#4f46e514",
        "ok": "#059669",
        "grid_dot": "#d9e2ec",
        "glow_1": "#0ea5e9",
        "glow_2": "#6366f1",
        "glow_op": "0.10",
        "bar_bg": "#e2e8f0",
        "chip_text": "#1e293b",
        "divider": "#e2e8f0",
    },
}


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def approx_text_w(text: str, font_size: float, mono: bool = False) -> float:
    if mono:
        return len(text) * font_size * 0.615
    width = 0.0
    for ch in text:
        if ch in "ilI.,:;!'|()[] ":
            width += font_size * 0.30
        elif ch in "mwMW@%#&":
            width += font_size * 0.86
        elif ch.isupper():
            width += font_size * 0.66
        elif ch.isdigit():
            width += font_size * 0.56
        elif ch in "/-–·+":
            width += font_size * 0.44
        else:
            width += font_size * 0.545
    return width


def svg_wrap(w: int, h: int, body: str, style: str = "") -> str:
    style_block = f"<style>{style}</style>" if style else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img">\n'
        f"{style_block}\n"
        f"{body}\n"
        f"</svg>\n"
    )


def hero_svg(mode: str) -> str:
    t = THEMES[mode]
    w, h = 1200, 310

    # Right-side bespoke geometric visual: hybrid network topology + DSP waveform
    cx, cy = 948, 122
    nodes = [
        (cx - 118, cy - 38, 5.5, t["accent"], "SYS"),
        (cx - 12, cy - 74, 4.5, t["accent_2"], "SEC"),
        (cx + 104, cy - 42, 5.0, t["accent"], "NET"),
        (cx + 124, cy + 28, 4.5, t["ok"], "AI"),
        (cx + 28, cy + 68, 5.0, t["accent_2"], "DSP"),
        (cx - 98, cy + 50, 4.5, t["accent"], "WEB"),
        (cx, cy, 7.5, t["accent"], ""),
    ]
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0),
        (6, 0), (6, 1), (6, 2), (6, 3), (6, 4), (6, 5),
    ]
    edge_svg = []
    for a, b in edges:
        x1, y1 = nodes[a][0], nodes[a][1]
        x2, y2 = nodes[b][0], nodes[b][1]
        stroke = t["accent"] if 6 in (a, b) else t["border"]
        op = "0.38" if 6 in (a, b) else "0.85"
        dash = ' stroke-dasharray="3 4"' if 6 in (a, b) else ""
        edge_svg.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="1.15" opacity="{op}"{dash}/>'
        )

    # Subtle DSP waveform bars along bottom-right inside a tiny telemetry capsule
    bars = []
    bar_heights = [8, 14, 22, 16, 28, 34, 20, 12, 26, 32, 18, 10, 24, 30, 15, 9]
    bx0 = 782
    by_mid = 258
    for i, bh in enumerate(bar_heights):
        x = bx0 + i * 10
        color = t["accent"] if i % 3 != 1 else t["accent_2"]
        dur = 1.6 + (i % 5) * 0.25
        min_h = max(4, bh * 0.35)
        bars.append(
            f'<rect x="{x}" y="{by_mid - bh / 2:.1f}" width="4" height="{bh}" rx="2" '
            f'fill="{color}" opacity="0.72">'
            f'<animate attributeName="height" values="{bh};{min_h:.1f};{bh}" dur="{dur:.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{by_mid - bh / 2:.1f};{by_mid - min_h / 2:.1f};{by_mid - bh / 2:.1f}" dur="{dur:.2f}s" repeatCount="indefinite"/>'
            f'</rect>'
        )

    node_svg = []
    for idx, (nx, ny, r, col, label) in enumerate(nodes):
        if idx == 6:
            node_svg.append(
                f'<circle cx="{nx}" cy="{ny}" r="22" fill="none" stroke="{t["accent"]}" stroke-width="1" opacity="0.35">'
                f'<animate attributeName="r" values="14;32;14" dur="4s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.5;0.08;0.5" dur="4s" repeatCount="indefinite"/>'
                f'</circle>'
                f'<circle cx="{nx}" cy="{ny}" r="12" fill="{t["card_alt"]}" stroke="{col}" stroke-width="2"/>'
                f'<circle cx="{nx}" cy="{ny}" r="4.5" fill="{col}"/>'
            )
        else:
            node_svg.append(
                f'<circle cx="{nx}" cy="{ny}" r="{r + 4.5}" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>'
                f'<circle cx="{nx}" cy="{ny}" r="{r * 0.72:.1f}" fill="{col}"/>'
            )
            lx = nx + (12 if nx >= cx else -12)
            anchor = "start" if nx >= cx else "end"
            ly = ny + 3.5
            node_svg.append(
                f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" fill="{t["text_muted"]}" '
                f'font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.08em">{label}</text>'
            )

    style = (
        "@keyframes pulseDot { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }"
        ".dot-live { animation: pulseDot 2.8s ease-in-out infinite; }"
        "@media (prefers-reduced-motion: reduce) { .dot-live { animation: none; } }"
    )

    body = f"""
  <defs>
    <clipPath id="hero-clip-{mode}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="18"/>
    </clipPath>
    <pattern id="hero-dots-{mode}" width="26" height="26" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.05" fill="{t['grid_dot']}"/>
    </pattern>
    <radialGradient id="hero-g1-{mode}" cx="82%" cy="32%" r="48%">
      <stop offset="0%" stop-color="{t['glow_1']}" stop-opacity="{t['glow_op']}"/>
      <stop offset="100%" stop-color="{t['glow_1']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hero-g2-{mode}" cx="22%" cy="88%" r="45%">
      <stop offset="0%" stop-color="{t['glow_2']}" stop-opacity="{float(t['glow_op']) * 0.75:.3f}"/>
      <stop offset="100%" stop-color="{t['glow_2']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="hero-accent-{mode}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="100%" stop-color="{t['accent_2']}"/>
    </linearGradient>
    <linearGradient id="hero-fade-{mode}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['card']}" stop-opacity="0.92"/>
      <stop offset="56%" stop-color="{t['card']}" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="{t['card']}" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <g clip-path="url(#hero-clip-{mode})">
    <rect width="{w}" height="{h}" fill="{t['card']}"/>
    <rect width="{w}" height="{h}" fill="url(#hero-dots-{mode})" opacity="0.8"/>
    <rect width="{w}" height="{h}" fill="url(#hero-g1-{mode})"/>
    <rect width="{w}" height="{h}" fill="url(#hero-g2-{mode})"/>
    <rect width="{w}" height="{h}" fill="url(#hero-fade-{mode})"/>

    <!-- Subtle top hairline gradient accent -->
    <rect x="0" y="0" width="{w}" height="2.5" fill="url(#hero-accent-{mode})" opacity="0.85"/>

    <!-- Right-side orbital guides & network topology -->
    <circle cx="{cx}" cy="{cy}" r="94" fill="none" stroke="{t['border']}" stroke-width="1" opacity="0.5"/>
    <circle cx="{cx}" cy="{cy}" r="58" fill="none" stroke="{t['border']}" stroke-width="1" stroke-dasharray="4 6" opacity="0.6"/>
    {''.join(edge_svg)}
    {''.join(node_svg)}

    <!-- Subtle telemetry bar -->
    <rect x="766" y="232" width="186" height="52" rx="10" fill="{t['card_alt']}" stroke="{t['border']}" stroke-width="1" opacity="0.92"/>
    <g>{''.join(bars)}</g>
    <rect x="966" y="232" width="176" height="52" rx="10" fill="{t['card_alt']}" stroke="{t['border']}" stroke-width="1" opacity="0.92"/>
    <text x="984" y="253" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="0.08em">HANDLE</text>
    <text x="984" y="272" fill="{t['text']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="700">@YizusCZ</text>
    <circle cx="1120" cy="258" r="4" fill="{t['ok']}" class="dot-live"/>

    <!-- Left-side eyebrow status -->
    <rect x="54" y="48" width="278" height="28" rx="14" fill="{t['pill']}" stroke="{t['border']}" stroke-width="1"/>
    <circle cx="71" cy="62" r="4" fill="{t['ok']}" class="dot-live"/>
    <text x="84" y="66" fill="{t['text_sub']}" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="0.065em">YIZUSCZ · CYBERSEC · SYSTEMS · AI</text>

    <!-- Main Wordmark -->
    <text x="54" y="142" fill="{t['text']}" font-family="{FONT_SANS}" font-size="58" font-weight="800" letter-spacing="-0.035em">Yizus Rafael<tspan fill="{t['accent']}">.</tspan></text>

    <!-- Subtitle -->
    <text x="54" y="182" fill="{t['text_sub']}" font-family="{FONT_SANS}" font-size="18.5" font-weight="400">Building resilient systems, mobile audio engines, secure</text>
    <text x="54" y="208" fill="{t['text_sub']}" font-family="{FONT_SANS}" font-size="18.5" font-weight="400">networks and applied ML — always learning something new.</text>

    <!-- Terminal-flavored personality line -->
    <rect x="54" y="234" width="388" height="36" rx="9" fill="{t['card_alt']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="72" y="257" fill="{t['accent']}" font-family="{FONT_MONO}" font-size="13" font-weight="700">&gt;_</text>
    <text x="98" y="257" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="12.5">love/hate relationship with code &amp; life :3</text>
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="18" fill="none" stroke="{t['border']}" stroke-width="1"/>
"""
    return svg_wrap(w, h, body, style)


def focus_icon(kind: str, color: str) -> str:
    if kind == "shield":
        return (
            f'<path d="M12 3l7 3v5c0 4.5-3 7.9-7 10-4-2.1-7-5.5-7-10V6l7-3z" '
            f'fill="none" stroke="{color}" stroke-width="1.75" stroke-linejoin="round"/>'
            f'<path d="M9.5 12l1.8 1.8 3.6-3.8" fill="none" stroke="{color}" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    if kind == "cpu":
        return (
            f'<rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="none" stroke="{color}" stroke-width="1.75"/>'
            f'<rect x="9.5" y="9.5" width="5" height="5" rx="0.8" fill="{color}" opacity="0.28"/>'
            f'<path d="M9.5 3.5v3M14.5 3.5v3M9.5 17.5v3M14.5 17.5v3M3.5 9.5h3M3.5 14.5h3M17.5 9.5h3M17.5 14.5h3" '
            f'stroke="{color}" stroke-width="1.6" stroke-linecap="round"/>'
        )
    if kind == "wave":
        return (
            f'<path d="M4 12h2l2.2-6 3.1 12 2.9-9 2 3H20" fill="none" stroke="{color}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    # sparkles / nodes
    return (
        f'<circle cx="7" cy="7" r="2.2" fill="none" stroke="{color}" stroke-width="1.7"/>'
        f'<circle cx="17" cy="7" r="2.2" fill="none" stroke="{color}" stroke-width="1.7"/>'
        f'<circle cx="12" cy="17" r="2.2" fill="none" stroke="{color}" stroke-width="1.7"/>'
        f'<path d="M8.8 8.3L10.9 15M15.2 8.3L13.1 15M9.2 7h5.6" stroke="{color}" stroke-width="1.5" opacity="0.8"/>'
    )


def focus_svg(mode: str) -> str:
    t = THEMES[mode]
    w, h = 1200, 126
    items = [
        ("shield", "Cybersecurity & Networks", "eBGP · IPsec · WireGuard · Pentest", t["accent"]),
        ("cpu", "Systems & Telemetry", "Rust · WebRTC · ROS 2 · Linux", t["accent_2"]),
        ("wave", "Mobile & Audio DSP", "React Native · Kotlin · Expo · Skia", t["ok"]),
        ("nodes", "Applied ML & Full-Stack", "Keras · YOLO11 · TS · Node · SQL", t["accent"]),
    ]
    gap = 18
    cw = (w - gap * 3) / 4
    cards = []
    for i, (icon, title, sub, col) in enumerate(items):
        x = i * (cw + gap)
        cards.append(f"""
  <g transform="translate({x:.1f}, 0)">
    <rect x="0.5" y="0.5" width="{cw - 1:.1f}" height="{h - 1}" rx="14" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
    <rect x="20" y="22" width="38" height="38" rx="10" fill="{t['card_alt']}" stroke="{t['border']}" stroke-width="1"/>
    <g transform="translate(27, 29)">{focus_icon(icon, col)}</g>
    <text x="20" y="84" fill="{t['text']}" font-family="{FONT_SANS}" font-size="14.5" font-weight="700" letter-spacing="-0.01em">{esc(title)}</text>
    <text x="20" y="106" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="11.2">{esc(sub)}</text>
  </g>""")
    return svg_wrap(w, h, "\n".join(cards))


def mini_motif(kind: str, color: str, border: str) -> str:
    if kind == "audio":
        hs = [10, 18, 28, 20, 34, 24, 14, 26]
        return "".join(
            f'<rect x="{i * 7}" y="{38 - bh}" width="4" height="{bh}" rx="2" fill="{color}" opacity="{0.22 + (bh / 34) * 0.55:.2f}"/>'
            for i, bh in enumerate(hs)
        )
    if kind == "telemetry":
        return (
            f'<path d="M0 30 L12 30 L18 14 L26 36 L34 6 L42 28 L52 28" fill="none" stroke="{color}" '
            f'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" opacity="0.65"/>'
            f'<circle cx="52" cy="28" r="3" fill="{color}" opacity="0.8"/>'
        )
    if kind == "cnn":
        rects = []
        for idx, (ox, oy, s, op) in enumerate([(0, 10, 22, 0.25), (12, 6, 22, 0.42), (24, 2, 22, 0.65)]):
            rects.append(
                f'<rect x="{ox}" y="{oy}" width="{s}" height="{s}" rx="4" fill="{color}" '
                f'fill-opacity="{op * 0.45:.2f}" stroke="{color}" stroke-width="1.4" stroke-opacity="{op:.2f}"/>'
            )
        return "".join(rects)
    if kind == "civic":
        return (
            f'<path d="M26 2C18.5 2 13 7.5 13 15c0 9.5 13 21 13 21s13-11.5 13-21C39 7.5 33.5 2 26 2z" '
            f'fill="{color}" fill-opacity="0.16" stroke="{color}" stroke-width="1.7" stroke-opacity="0.65"/>'
            f'<circle cx="26" cy="14.5" r="4.5" fill="{color}" opacity="0.72"/>'
        )
    if kind == "network":
        return (
            f'<line x1="6" y1="30" x2="26" y2="10" stroke="{border}" stroke-width="1.6"/>'
            f'<line x1="26" y1="10" x2="46" y2="28" stroke="{border}" stroke-width="1.6"/>'
            f'<line x1="6" y1="30" x2="46" y2="28" stroke="{color}" stroke-width="1.4" stroke-dasharray="3 3" opacity="0.65"/>'
            f'<circle cx="6" cy="30" r="4.2" fill="{color}" opacity="0.75"/>'
            f'<circle cx="26" cy="10" r="4.8" fill="{color}" opacity="0.9"/>'
            f'<circle cx="46" cy="28" r="4.2" fill="{color}" opacity="0.55"/>'
        )
    # campus
    return (
        f'<rect x="4" y="14" width="16" height="22" rx="3" fill="{color}" fill-opacity="0.16" stroke="{color}" stroke-width="1.5" stroke-opacity="0.6"/>'
        f'<rect x="24" y="6" width="22" height="30" rx="3" fill="{color}" fill-opacity="0.22" stroke="{color}" stroke-width="1.5" stroke-opacity="0.75"/>'
        f'<line x1="29" y1="14" x2="41" y2="14" stroke="{color}" stroke-width="1.5" stroke-linecap="round" opacity="0.7"/>'
        f'<line x1="29" y1="21" x2="37" y2="21" stroke="{color}" stroke-width="1.5" stroke-linecap="round" opacity="0.55"/>'
    )


PROJECTS = [
    {
        "slug": "quartzplayer",
        "title": "QuartzPlayer",
        "tag": "MOBILE · DSP",
        "desc1": "Hi-Res Android music player with native ExoPlayer DSP,",
        "desc2": "local Rust AI stem separation, GPU visuals & sync rooms.",
        "lang": "TypeScript",
        "lang_color": "#3178c6",
        "extra": "Rust · Kotlin · Expo",
        "metric": "v1.0.9 · ★ 1",
        "motif": "audio",
        "accent_key": "accent",
    },
    {
        "slug": "ros2",
        "title": "ROS2-Telemetry-Bridge",
        "tag": "SYSTEMS · ROBOTICS",
        "desc1": "Zero-deserialization CDR bridge for ROS 2 Jazzy over",
        "desc2": "WebRTC DataChannels (UDP/SCTP) without HoL blocking.",
        "lang": "Rust",
        "lang_color": "#dea584",
        "extra": "Python · WebRTC · Docker",
        "metric": "0.8 ms P99",
        "motif": "telemetry",
        "accent_key": "accent_2",
    },
    {
        "slug": "lla",
        "title": "LLA-Detection-CNN",
        "tag": "DEEP LEARNING",
        "desc1": "Acute Lymphoblastic Leukemia triage on blood smears",
        "desc2": "with patient-level splits, 5-CNN ensemble & Grad-CAM.",
        "lang": "Python",
        "lang_color": "#3572A5",
        "extra": "TensorFlow · YOLO11 · SAM 2",
        "metric": "AUC 0.937",
        "motif": "cnn",
        "accent_key": "ok",
    },
    {
        "slug": "celaya",
        "title": "Celaya Reporta",
        "tag": "HACKATHON · AI",
        "desc1": "Citizen reporting PWA using Gemini to classify street",
        "desc2": "issues from photos/text and route them to municipal SIAC.",
        "lang": "TypeScript",
        "lang_color": "#3178c6",
        "extra": "Node 26 · PWA · SQLite",
        "metric": "178 tests · Live",
        "motif": "civic",
        "accent_key": "accent",
    },
    {
        "slug": "sabanatech",
        "title": "SabanaTech-Infra-Network",
        "tag": "NETWORKING · SEC",
        "desc1": "Dual-stack corporate network in GNS3 with pfSense edge,",
        "desc2": "eBGP peering, IPsec IKEv2, WireGuard VPN & ISP failover.",
        "lang": "Python",
        "lang_color": "#3572A5",
        "extra": "pfSense · VyOS · FRR",
        "metric": "eBGP · IPsec",
        "motif": "network",
        "accent_key": "accent_2",
    },
    {
        "slug": "beehub",
        "title": "BeeHub (App UG)",
        "tag": "MOBILE · CAMPUS",
        "desc1": "All-in-one companion app for Universidad de Guanajuato",
        "desc2": "students: digital ID, campus map, schedules & cafeteria.",
        "lang": "TypeScript",
        "lang_color": "#3178c6",
        "extra": "React Native · Supabase",
        "metric": "Alpha · 168 tests",
        "motif": "campus",
        "accent_key": "ok",
    },
]


def project_card_svg(proj: dict, mode: str) -> str:
    t = THEMES[mode]
    w, h = 588, 198
    accent = t[proj["accent_key"]]
    tag_w = approx_text_w(proj["tag"], 10.0, mono=True) + 20
    metric_w = approx_text_w(proj["metric"], 11.0, mono=True) + 22

    body = f"""
  <defs>
    <clipPath id="card-{proj['slug']}-{mode}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16"/>
    </clipPath>
    <radialGradient id="cg-{proj['slug']}-{mode}" cx="95%" cy="10%" r="55%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="{0.11 if mode == 'dark' else 0.08}"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <g clip-path="url(#card-{proj['slug']}-{mode})">
    <rect width="{w}" height="{h}" fill="{t['card']}"/>
    <rect width="{w}" height="{h}" fill="url(#cg-{proj['slug']}-{mode})"/>
    <!-- Left subtle accent bar -->
    <rect x="0" y="28" width="3" height="44" rx="1.5" fill="{accent}" opacity="0.85"/>

    <!-- Top tag pill -->
    <rect x="26" y="24" width="{tag_w:.1f}" height="24" rx="6" fill="{t['pill']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="{26 + tag_w / 2:.1f}" y="39.5" text-anchor="middle" fill="{accent}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="0.06em">{esc(proj['tag'])}</text>

    <!-- Domain motif graphic (top-right) -->
    <g transform="translate({w - 86}, 22)">
      {mini_motif(proj['motif'], accent, t['border'])}
    </g>

    <!-- Title -->
    <text x="26" y="80" fill="{t['text']}" font-family="{FONT_SANS}" font-size="21" font-weight="750" letter-spacing="-0.02em">{esc(proj['title'])}</text>

    <!-- Description -->
    <text x="26" y="108" fill="{t['text_sub']}" font-family="{FONT_SANS}" font-size="13.8">{esc(proj['desc1'])}</text>
    <text x="26" y="129" fill="{t['text_sub']}" font-family="{FONT_SANS}" font-size="13.8">{esc(proj['desc2'])}</text>

    <!-- Hairline divider -->
    <line x1="26" y1="149" x2="{w - 26}" y2="149" stroke="{t['divider']}" stroke-width="1"/>

    <!-- Bottom row: Language dot + stack + metric badge -->
    <circle cx="32" cy="173" r="4.5" fill="{proj['lang_color']}"/>
    <text x="44" y="177.5" fill="{t['text']}" font-family="{FONT_MONO}" font-size="12" font-weight="600">{esc(proj['lang'])}<tspan dx="8" fill="{t['text_muted']}" font-size="11.5" font-weight="400">· {esc(proj['extra'])}</tspan></text>

    <rect x="{w - 26 - metric_w:.1f}" y="160" width="{metric_w:.1f}" height="25" rx="7" fill="{t['card_alt']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="{w - 26 - metric_w / 2:.1f}" y="176.5" text-anchor="middle" fill="{t['text_sub']}" font-family="{FONT_MONO}" font-size="10.8" font-weight="600">{esc(proj['metric'])}</text>
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
"""
    return svg_wrap(w, h, body)


STACK_GROUPS = [
    (
        "LANGUAGES",
        "accent",
        [
            ("TypeScript", "#3178c6"),
            ("Rust", "#dea584"),
            ("Python", "#3572A5"),
            ("Kotlin", "#A97BFF"),
            ("JavaScript", "#f1e05a"),
            ("PHP", "#777BB4"),
            ("C / C++", "#00599C"),
            ("C#", "#512BD4"),
            ("Java", "#ED8B00"),
            ("SQL", "#336791"),
        ],
    ),
    (
        "MOBILE & FRONTEND",
        "accent_2",
        [
            ("React Native", "#61DAFB"),
            ("Expo", "#8b949e"),
            ("React", "#61DAFB"),
            ("Astro", "#FF5D01"),
            ("Tailwind CSS", "#38BDF8"),
            ("HTML5 / CSS3", "#E34F26"),
            ("Vite", "#646CFF"),
            ("Skia / Reanimated", "#A78BFA"),
        ],
    ),
    (
        "BACKEND, DATA & AI",
        "ok",
        [
            ("Node.js", "#5FA04E"),
            ("Express", "#94a3b8"),
            ("Supabase", "#3ECF8E"),
            ("PostgreSQL", "#4169E1"),
            ("SQL Server", "#CC2927"),
            ("SQLite / MySQL", "#38bdf8"),
            ("TensorFlow / Keras", "#FF6F00"),
            ("YOLO11 · ONNX", "#22d3ee"),
            ("Gemini API", "#8E75B2"),
        ],
    ),
    (
        "SECURITY, NETWORKS & OPS",
        "accent",
        [
            ("Linux", "#FCC624"),
            ("Docker", "#2496ED"),
            ("ROS 2 Jazzy", "#60A5FA"),
            ("WebRTC", "#34D399"),
            ("GNS3", "#1f6feb"),
            ("pfSense / VyOS", "#f5a800"),
            ("IPsec / WireGuard", "#ef4444"),
            ("Nginx", "#009639"),
            ("Git / GitHub", "#F05033"),
            ("Vercel", "#94a3b8"),
        ],
    ),
]


def stack_svg(mode: str) -> str:
    t = THEMES[mode]
    w = 1200
    pad_x = 26
    pad_y = 24
    col_gap = 20
    row_gap = 20
    cw = (w - col_gap) / 2
    ch = 136
    h = int(ch * 2 + row_gap)

    sections = []
    for idx, (label, accent_key, pills) in enumerate(STACK_GROUPS):
        col = idx % 2
        row = idx // 2
        gx = col * (cw + col_gap)
        gy = row * (ch + row_gap)
        accent = t[accent_key]

        pill_els = []
        px, py = pad_x, 52
        max_x = cw - pad_x
        pill_h = 28
        pill_gap_x = 8
        pill_gap_y = 9
        for name, color in pills:
            pw = approx_text_w(name, 11.8) + 28
            if px + pw > max_x and px > pad_x:
                px = pad_x
                py += pill_h + pill_gap_y
            pill_els.append(
                f'<rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{pill_h}" rx="7" '
                f'fill="{t["pill"]}" stroke="{t["border"]}" stroke-width="1"/>'
                f'<circle cx="{px + 12:.1f}" cy="{py + pill_h / 2:.1f}" r="3.6" fill="{color}"/>'
                f'<text x="{px + 21:.1f}" y="{py + 18.2:.1f}" fill="{t["chip_text"]}" '
                f'font-family="{FONT_SANS}" font-size="11.8" font-weight="550">{esc(name)}</text>'
            )
            px += pw + pill_gap_x

        sections.append(f"""
  <g transform="translate({gx:.1f}, {gy:.1f})">
    <rect x="0.5" y="0.5" width="{cw - 1:.1f}" height="{ch - 1}" rx="16" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
    <rect x="{pad_x}" y="22" width="3" height="14" rx="1.5" fill="{accent}"/>
    <text x="{pad_x + 11}" y="33" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="0.09em">{esc(label)}</text>
    {''.join(pill_els)}
  </g>""")

    return svg_wrap(w, h, "\n".join(sections))


def footer_svg(mode: str) -> str:
    t = THEMES[mode]
    w, h = 1200, 92
    body = f"""
  <defs>
    <linearGradient id="ft-line-{mode}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="25%" stop-color="{t['accent']}" stop-opacity="0.7"/>
      <stop offset="75%" stop-color="{t['accent_2']}" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="{t['accent_2']}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="120" y="0.5" width="{w - 240}" height="1.5" fill="url(#ft-line-{mode})"/>
  <text x="34" y="42" fill="{t['text_sub']}" font-family="{FONT_SANS}" font-size="15" font-style="italic">“Anything that can go wrong will go wrong.”</text>
  <text x="34" y="65" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="11.5">— Murphy’s Law</text>
  <text x="{w - 34}" y="44" text-anchor="end" fill="{t['text']}" font-family="{FONT_MONO}" font-size="13" font-weight="700">YizusCZ<tspan fill="{t['accent']}">.</tspan></text>
  <text x="{w - 34}" y="65" text-anchor="end" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="11">Always curious · Always shipping</text>
"""
    return svg_wrap(w, h, body)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        (ASSETS / f"hero-{mode}.svg").write_text(hero_svg(mode), encoding="utf-8")
        (ASSETS / f"focus-{mode}.svg").write_text(focus_svg(mode), encoding="utf-8")
        (ASSETS / f"stack-{mode}.svg").write_text(stack_svg(mode), encoding="utf-8")
        (ASSETS / f"footer-{mode}.svg").write_text(footer_svg(mode), encoding="utf-8")
        for proj in PROJECTS:
            (ASSETS / f"proj-{proj['slug']}-{mode}.svg").write_text(
                project_card_svg(proj, mode), encoding="utf-8"
            )
    count = len(list(ASSETS.glob("*.svg")))
    print(f"Generated {count} SVGs in {ASSETS}")


if __name__ == "__main__":
    main()
