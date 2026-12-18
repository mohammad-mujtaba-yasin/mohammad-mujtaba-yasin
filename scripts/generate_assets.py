"""Generate original local SVG assets for the GitHub profile README.

Uses Python standard library only. Reads data/*.json and writes assets/*.svg.
"""

from __future__ import annotations

import json
import math
import random
import re
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"

# Palette: deep espresso, cream, caramel/gold, single soft pink accent
BG_DEEP = "#14100E"
BG_CARD = "#1B1512"
BG_PANEL = "#231B17"
SURFACE_DESK = "#2C211B"
SURFACE_DESK_TOP = "#3A2C24"
BORDER = "#3E3028"
BORDER_WARM = "#5B4434"
CREAM = "#F4EBDD"
CREAM_MUTED = "#C7B8A5"
CREAM_DIM = "#8E7E6C"
CARAMEL = "#D8A15E"
GOLD = "#EAB875"
PINK = "#E699A8"

# Muted-to-bright green scale strictly for contribution density (greener = busier)
CONTRIB_COLORS = [
    "#261F1B",  # 0: none
    "#2F5038",  # 1: light
    "#42774E",  # 2: moderate
    "#5EA267",  # 3: active
    "#86CC7F",  # 4: busy
]

FONT_UI = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

# Crisp 5x7 pixel font for the handcrafted YASIN hero sign
def load_json(name: str) -> dict | list:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


PIXEL_RUN = re.compile(r'(?:<path d="M[^"]*z" fill="#\w+"/>)+')
PIXEL = re.compile(r'<path d="(M[^"]*z)" fill="(#\w+)"/>')


def merge_pixels(svg: str) -> str:
    """Fold neighbouring same-colour pixel paths into one path to keep files small."""
    def merge(run: re.Match) -> str:
        out: list[list[str]] = []
        for d, fill in PIXEL.findall(run.group(0)):
            if out and out[-1][1] == fill:
                out[-1][0] += d
            else:
                out.append([d, fill])
        return "".join(f'<path d="{d}" fill="{fill}"/>' for d, fill in out)
    return PIXEL_RUN.sub(merge, svg)


def write_svg(name: str, content: str) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / name).write_text(merge_pixels(content.strip()) + "\n", encoding="utf-8")


def px(x: float, y: float, w: float, h: float, fill: str, opacity: float | None = None) -> str:
    if opacity is not None:
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" fill-opacity="{opacity:.2f}"/>'
    return f'<path d="M{x} {y}h{w}v{h}h-{w}z" fill="{fill}"/>'


def bitmap(rows: list[str], x: float, y: float, s: int, colors: dict[str, str]) -> str:
    out: list[str] = []
    for ry, row in enumerate(rows):
        for rx, key in enumerate(row):
            if key in colors:
                out.append(px(round(x + rx * s), round(y + ry * s), s, s, colors[key]))
    return "".join(out)


# ---------------------------------------------------------------------------
# Display type. Fraunces outlines (SIL OFL) baked by build_display_glyphs.py,
# drawn as <use> paths so GitHub shows the vintage serif without webfonts.
# ---------------------------------------------------------------------------
_DISPLAY: dict | None = None
CSS_BASE = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
GRAIN_DEFS = (
    '<filter id="grain" x="0" y="0" width="100%" height="100%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>'
    '<feColorMatrix values="0 0 0 0 .96 0 0 0 0 .86 0 0 0 0 .70 0 0 0 1.6 -.62"/></filter>'
    '<radialGradient id="vig" cx="50%" cy="46%" r="72%">'
    '<stop offset=".62" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".5"/>'
    "</radialGradient>"
)


def display_font() -> dict:
    global _DISPLAY
    if _DISPLAY is None:
        _DISPLAY = load_json("display_glyphs.json")
    return _DISPLAY


class Svg:
    """One SVG file: collects glyph defs (stored once) and extra CSS."""

    def __init__(self, width: int, height: int, label: str) -> None:
        self.width, self.height, self.label = width, height, label
        self.glyph_defs: dict[str, str] = {}
        self.css: list[str] = []

    def glyph(self, style: str, ch: str) -> str:
        gid = f"{style[0]}{ord(ch)}"
        if gid not in self.glyph_defs:
            d = display_font()[style]["glyphs"][ch][1]
            self.glyph_defs[gid] = f'<path id="{gid}" d="{d}"/>'
        return gid

    def render(self, body: str, extra_defs: str = "") -> str:
        w, h = self.width, self.height
        label = escape(self.label, {'"': "&quot;"})
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{label}"><title>{label}</title>'
            f'<defs>{GRAIN_DEFS}<clipPath id="clip"><rect width="{w}" height="{h}" rx="20"/></clipPath>'
            f'{"".join(self.glyph_defs.values())}{extra_defs}</defs>'
            f'<style>{CSS_BASE}{"".join(self.css)}</style>'
            f'<g clip-path="url(#clip)">{body}'
            f'<rect width="{w}" height="{h}" filter="url(#grain)" opacity=".09"/>'
            f'<rect width="{w}" height="{h}" fill="url(#vig)"/></g>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="20" fill="none" stroke="{BORDER}" stroke-width="1.5"/>'
            "</svg>"
        )


Part = tuple[str, str, str]  # (text, "regular" | "italic", fill)


def layout_serif(parts: list[Part], size: float, track: float) -> tuple[list[tuple], float]:
    items: list[tuple] = []
    x = 0.0
    for text, style, fill in parts:
        font = display_font()[style]
        k = size / font["upm"]
        prev = None
        for ch in text:
            glyph = font["glyphs"].get(ch)
            if glyph is None:
                x += (0.24 if ch == " " else 0.3) * size
                prev = None
                continue
            if prev:
                x += font["kern"].get(prev + ch, 0) * k
            items.append((style, ch, x, fill))
            x += glyph[0] * k + track * size
            prev = ch
    return items, x - track * size


def serif_line(
    doc: Svg,
    parts: list[Part],
    x: float,
    y: float,
    size: float,
    anchor: str = "middle",
    max_w: float | None = None,
    track: float = -0.012,
    shadow: str | None = None,
) -> str:
    """Draw mixed regular/italic display text; shrinks to max_w when needed."""
    items, width = layout_serif(parts, size, track)
    if max_w and width > max_w:
        size *= max_w / width
        items, width = layout_serif(parts, size, track)
    x0 = x - width / 2 if anchor == "middle" else x - width if anchor == "end" else x
    k = size / display_font()["regular"]["upm"]

    def group(dx: float, dy: float, color: str | None) -> str:
        uses = "".join(
            f'<use href="#{doc.glyph(style, ch)}" x="{gx / k:.0f}" fill="{color or fill}"/>'
            for style, ch, gx, fill in items
        )
        return f'<g transform="translate({x0 + dx:.1f} {y + dy:.1f}) scale({k:.4f})">{uses}</g>'

    shadow_svg = group(size * 0.035, size * 0.04, shadow) if shadow else ""
    return shadow_svg + group(0, 0, None)


def spaced(text: str, x: float, y: float, size: float, fill: str, ls: float = 4.0,
           anchor: str = "middle", weight: int = 600, font: str = FONT_UI) -> str:
    shift = ls / 2 if anchor == "middle" else 0
    return (
        f'<text x="{x + shift:.1f}" y="{y:.1f}" fill="{fill}" font-family="{font}" font-size="{size}" '
        f'font-weight="{weight}" letter-spacing="{ls}" text-anchor="{anchor}">{escape(text)}</text>'
    )


def oval_label(text: str, x: float, y: float, color: str, size: float = 12, ls: float = 3.6,
               anchor: str = "middle") -> tuple[str, float]:
    """Thin pill outline around tiny letter-spaced caps (the REGULAR / ITALIC tag)."""
    w = len(text) * (size * 0.64 + ls) - ls + 34
    h = size + 16
    left = x - w / 2 if anchor == "middle" else x
    svg = (
        f'<rect x="{left:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h}" rx="{h / 2}" '
        f'fill="none" stroke="{color}" stroke-width="1.3"/>'
        + spaced(text, left + w / 2, y + size * 0.36, size, color, ls)
    )
    return svg, w


def section_heading(doc: Svg, label: str, parts: list[Part], sub: str, size: float = 78) -> str:
    """Poster-style heading: oval micro-label, big serif line, letter-spaced subline."""
    oval, w = oval_label(label, 480, 50, GOLD)
    rules = (
        px(round(480 - w / 2 - 128), 50, 104, 1, BORDER_WARM) + px(round(480 - w / 2 - 18), 48, 5, 5, GOLD)
        + px(round(480 + w / 2 + 24), 50, 104, 1, BORDER_WARM) + px(round(480 + w / 2 + 13), 48, 5, 5, GOLD)
    )
    return (
        rules + oval
        + serif_line(doc, parts, 480, 140, size, max_w=860, shadow="#0A0807")
        + spaced(sub, 480, 178, 12, CREAM_DIM, ls=4.5)
    )


def twinkle_stars(rng: random.Random, n: int, x0: int, x1: int, y0: int, y1: int) -> str:
    out: list[str] = []
    for i in range(n):
        x, y = rng.randrange(x0, x1, 2), rng.randrange(y0, y1, 2)
        color = rng.choice([CREAM, CREAM, CREAM_MUTED, GOLD, PINK])
        anim = f' class="tw" style="animation-delay:{rng.uniform(0, 3.4):.1f}s"' if i % 3 == 0 else ""
        if rng.random() < 0.15:
            star = px(x - 2, y, 6, 2, color) + px(x, y - 2, 2, 6, color)
        else:
            star = px(x, y, 2 + 2 * (rng.random() < 0.3), 2, color)
        out.append(f"<g{anim}>{star}</g>" if anim else star)
    return "".join(out)


TWINKLE_CSS = ".tw{animation:tw 3.4s ease-in-out infinite}@keyframes tw{0%,100%{opacity:1}50%{opacity:.15}}"
STEAM_CSS = (
    ".st{animation:st 3.6s ease-in-out infinite}"
    "@keyframes st{0%{transform:translateY(6px);opacity:0}40%{opacity:.65}100%{transform:translateY(-16px);opacity:0}}"
)
GLOW_CSS = ".glow{animation:gl 5s ease-in-out infinite}@keyframes gl{0%,100%{opacity:1}50%{opacity:.62}}"


def steam(xs: list[float], y: float, color: str = CREAM) -> str:
    return "".join(
        f'<path class="st" style="animation-delay:{i * 0.9:.1f}s" opacity=".5" d="M{x} {y} q-6 -8 0 -16 q6 -8 0 -16" '
        f'fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round"/>'
        for i, x in enumerate(xs)
    )


CHAI_ICON = [
    "..1..1....",
    ".1..1.....",
    "..........",
    "1111111...",
    "1222221.11",
    "1222221..1",
    "1222221.11",
    ".11111....",
    "111111111.",
]
SHIP_ICON = [
    "....1....",
    "...111...",
    "..11211..",
    "..12221..",
    "..11211..",
    "..11111..",
    ".1111111.",
    "11.111.11",
    "...333...",
    "....3....",
]


def code_icon() -> list[str]:
    grid = [["."] * 13 for _ in range(7)]
    left = [(3, 0), (2, 1), (1, 2), (0, 3), (1, 4), (2, 5), (3, 6)]
    slash = [(8, 0), (7, 1), (7, 2), (6, 3), (5, 4), (5, 5), (4, 6)]
    for x, y in left:
        grid[y][x] = "1"
        grid[y][12 - x] = "1"
    for x, y in slash:
        grid[y][x] = "3"
    return ["".join(r) for r in grid]


# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------
def render_hero(contrib: dict) -> None:
    stage = max(1, min(4, int(contrib.get("activity_stage", 1) or 1)))
    W, H = 960, 560
    doc = Svg(W, H, "Pixel-art night desk with MUJTABA in a cream vintage serif over a starry city window, "
                    "a warm lamp, a laptop with code, an NFC phone menu, steaming chai and a plant.")
    doc.css += [TWINKLE_CSS, STEAM_CSS, GLOW_CSS,
                ".cur{animation:bl 1.1s steps(1) infinite}@keyframes bl{50%{opacity:0}}",
                ".nfc{animation:nf 2.4s ease-out infinite}@keyframes nf{0%{opacity:0}35%{opacity:.95}100%{opacity:0}}"]
    rng = random.Random(1947)
    defs = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0D0A10"/>'
        '<stop offset=".72" stop-color="#1D1418"/><stop offset="1" stop-color="#3A2127"/></linearGradient>'
        f'<linearGradient id="cone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GOLD}" stop-opacity=".42"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>'
        f'<radialGradient id="shade"><stop offset="0" stop-color="{BG_DEEP}" stop-opacity=".8"/>'
        f'<stop offset="1" stop-color="{BG_DEEP}" stop-opacity="0"/></radialGradient>'
    )
    wx, wy, ww, wh = 88, 26, 784, 336
    b: list[str] = [f'<rect width="{W}" height="{H}" fill="{BG_DEEP}"/>', '<g shape-rendering="crispEdges">']
    # Window: frame, sky, stars, moon, skyline, curtains, sill.
    b.append(px(wx - 10, wy - 10, ww + 20, wh + 20, BORDER_WARM))
    b.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="url(#sky)"/>')
    b.append(twinkle_stars(rng, 54, wx + 40, wx + ww - 40, wy + 8, wy + 230))
    mx, my, r = wx + ww - 104, wy + 64, 22
    for dy in range(-r, r + 1, 4):
        half = int(math.sqrt(max(r * r - dy * dy, 0)))
        b.append(px(mx - half, my + dy, 2 * half, 4, CREAM))
        b.append(px(mx - half + 10, my + dy - 4, max(2 * half - 6, 0), 4, "#1A1216", 0.9))
    x = wx
    while x < wx + ww:
        bw, bh = rng.randrange(34, 72, 2), rng.randrange(18, 58, 2)
        bw = min(bw, wx + ww - x)
        top = wy + wh - bh
        b.append(px(x, top, bw, bh, rng.choice(["#1B1416", "#221A1B", "#191214"])))
        for wy_ in range(top + 6, wy + wh - 4, 8):
            for wx_ in range(x + 5, x + bw - 6, 8):
                roll = rng.random()
                if roll < 0.16:
                    b.append(px(wx_, wy_, 4, 4, GOLD, 0.75))
                elif roll < 0.19:
                    b.append(px(wx_, wy_, 4, 4, PINK, 0.7))
        x += bw
    for side in (wx, wx + ww - 34):
        b.append(px(side, wy, 34, wh, "#341F24"))
        b.append(px(side + 8, wy, 4, wh, "#452930"))
        b.append(px(side + 22, wy, 4, wh, "#2A181C"))
    b.append(px(wx - 26, wy + wh + 10, ww + 52, 12, SURFACE_DESK_TOP))
    b.append(px(wx - 26, wy + wh + 22, ww + 52, 6, SURFACE_DESK))
    b.append("</g>")
    # Title block.
    b.append(f'<ellipse cx="480" cy="178" rx="380" ry="128" fill="url(#shade)"/>')
    b.append(oval_label("INTRODUCING", 480, 72, GOLD)[0])
    b.append(serif_line(doc, [("MUJTABA", "regular", CREAM)], 480, 236, 156, max_w=820, track=-0.02, shadow="#070505"))
    b.append(spaced("MOHAMMAD MUJTABA YASIN", 480, 266, 15, GOLD, ls=7))
    b.append(spaced("B.TECH CSE  ·  AI / ML  ·  WEB & PYTHON", 480, 288, 12, CREAM_MUTED, ls=4.5))
    # Lamp glow cone (brighter with recent activity).
    glow = 0.55 + 0.12 * stage
    b.append(f'<g class="glow" opacity="{glow:.2f}"><polygon points="138,358 206,358 330,440 30,440" fill="url(#cone)"/>'
             f'<ellipse cx="176" cy="442" rx="160" ry="16" fill="{GOLD}" opacity=".22"/></g>')
    b.append('<g shape-rendering="crispEdges">')
    # Desk.
    b.append(px(0, 438, W, 14, SURFACE_DESK_TOP) + px(0, 438, W, 3, "#4A392E") + px(0, 452, W, 108, SURFACE_DESK))
    for y in (492, 530):
        b.append(px(0, y, W, 2, "#241A15"))
    for x, y in ((210, 454), (520, 494), (760, 454), (380, 532), (860, 532)):
        b.append(px(x, y, 2, 36, "#241A15"))
    # Lamp.
    b.append(px(74, 424, 64, 14, CARAMEL) + px(80, 418, 52, 6, "#B8833F") + px(102, 348, 8, 72, "#B8833F"))
    b.append(px(98, 338, 16, 14, CARAMEL))
    b.append('<path d="M106 344 L150 330" stroke="#B8833F" stroke-width="8"/>')
    b.append(f'<polygon points="128,326 196,326 212,358 112,358" fill="{CARAMEL}"/>')
    b.append(px(146, 316, 32, 12, "#B8833F") + px(124, 352, 80, 6, "#9C6E3A") + px(150, 358, 24, 6, GOLD))
    # Books.
    for i, (bw, color) in enumerate(((80, "#9C6E3A"), (70, "#B06F7C"), (76, CREAM_MUTED))):
        b.append(px(232 + i * 3, 424 - i * 12, bw, 12, color) + px(240 + i * 3, 428 - i * 12, bw - 20, 2, "#000", 0.2))
    b.append("</g>")
    # Laptop with code.
    b.append(f'<rect x="340" y="304" width="248" height="126" rx="7" fill="#2E241E"/>'
             f'<rect x="350" y="313" width="228" height="108" rx="3" fill="#0F0C0B"/>'
             f'<rect x="350" y="313" width="228" height="108" fill="{GOLD}" opacity=".04"/>')
    code = [
        f'<tspan fill="{CREAM_DIM}">1 </tspan><tspan fill="{PINK}">def</tspan> <tspan fill="{GOLD}">build</tspan><tspan fill="{CREAM}">(idea):</tspan>',
        f'<tspan fill="{CREAM_DIM}">2 </tspan><tspan fill="{CREAM}">  docs = </tspan><tspan fill="{GOLD}">read</tspan><tspan fill="{CREAM}">(idea)</tspan>',
        f'<tspan fill="{CREAM_DIM}">3 </tspan><tspan fill="{CREAM}">  index = </tspan><tspan fill="{GOLD}">embed</tspan><tspan fill="{CREAM}">(docs)</tspan>',
        f'<tspan fill="{CREAM_DIM}">4 </tspan><tspan fill="{PINK}">  return</tspan> <tspan fill="{GOLD}">ship</tspan><tspan fill="{CREAM}">(index)</tspan>',
        f'<tspan fill="{CREAM_DIM}">5 </tspan>',
    ]
    for i, line in enumerate(code):
        b.append(f'<text x="362" y="{333 + i * 19}" font-family="{FONT_MONO}" font-size="13" xml:space="preserve">{line}</text>')
    b.append(f'<rect class="cur" x="382" y="{333 + 4 * 19 - 11}" width="8" height="14" fill="{GOLD}"/>')
    b.append('<polygon points="326,442 602,442 592,430 336,430" fill="#3B2F27"/>'
             + px(326, 442, 276, 3, "#241B16") + px(440, 434, 48, 3, "#2A211B"))
    # Phone with NFC menu and pulsing tap waves.
    b.append(px(634, 428, 40, 10, "#3B2F27"))
    b.append(f'<rect x="630" y="346" width="48" height="86" rx="7" fill="#0F0C0B" stroke="#4A3A30" stroke-width="2"/>'
             f'<rect x="635" y="354" width="38" height="68" rx="3" fill="{CREAM}"/>')
    b.append('<g shape-rendering="crispEdges">' + px(635, 354, 38, 12, CARAMEL))
    for i in range(4):
        b.append(px(640, 372 + i * 12, 22, 4, "#6B5646") + px(665, 372 + i * 12, 4, 4, PINK if i == 1 else CARAMEL))
    b.append("</g>")
    for i, rr in enumerate((10, 19, 28)):
        b.append(f'<path class="nfc" style="animation-delay:{i * 0.4:.1f}s" opacity=".6" '
                 f'd="M{654 - rr} {336} A{rr} {rr} 0 0 1 {654 + rr} {336}" fill="none" stroke="{PINK}" stroke-width="3"/>')
    # Chai.
    b.append('<g shape-rendering="crispEdges">'
             + px(700, 432, 64, 6, CREAM_MUTED) + px(710, 404, 42, 28, CREAM) + px(712, 404, 38, 6, CARAMEL)
             + px(710, 416, 42, 4, PINK) + px(714, 432, 34, 2, "#B8A893") + "</g>")
    b.append(f'<rect x="751" y="410" width="11" height="14" fill="none" stroke="{CREAM}" stroke-width="4"/>')
    b.append(steam([720, 731, 742], 398))
    # Plant grows with activity stage.
    b.append('<g shape-rendering="crispEdges">' + px(808, 398, 64, 10, "#A0643A") + px(814, 408, 52, 30, "#8A5530"))
    tiers = stage + 1
    b.append(px(838, 398 - 14 * tiers, 4, 14 * tiers, "#4E7A50"))
    for t in range(tiers):
        y = 398 - 14 * (t + 1)
        lw = 26 - t * 4
        b.append(px(838 - lw, y, lw, 8, "#4E7A50" if t % 2 else "#5EA267"))
        b.append(px(842, y + 6, lw, 8, "#5EA267" if t % 2 else "#4E7A50"))
    if stage >= 3:
        b.append(px(836, 398 - 14 * tiers - 8, 8, 8, PINK))
    b.append("</g>")
    write_svg("hero.svg", doc.render("".join(b), defs))


# ---------------------------------------------------------------------------
# Project cards: one wide card each, with its own pixel scene.
# ---------------------------------------------------------------------------
CARD_TAGLINES = {
    "free-rag-document-chat": "Upload a PDF or DOCX, ask questions, get cited answers.",
    "gesturefx-live": "Hand gestures drive live Canvas filters. Video stays local.",
    "fittgame-app": "Local-first fitness PWA with camera or no-camera PosePlay.",
    "amp-gen-material-passport": "Scanned BoQ in, structured data and embodied carbon out.",
    "cafeteria-food-order-system": "Ordering with live billing, itemized invoices, MySQL history.",
}


def scene_rag() -> str:
    s = [px(46, 26, 112, 150, CREAM),
         '<polygon points="136,26 158,26 158,48" fill="#231B17"/>',
         '<polygon points="136,26 136,48 158,48" fill="#D9CBB6"/>',
         px(58, 40, 60, 8, CARAMEL)]
    for i, w in enumerate((84, 70, 88, 62, 80, 74, 56)):
        y = 60 + i * 15
        if i == 3:
            s.append(px(54, y - 3, 96, 11, GOLD, 0.55))
        s.append(px(58, y, w, 5, "#A8977F"))
    for i in range(5):
        s.append(px(152 + i * 6, 105 - i * 2, 3, 3, GOLD))
    s.append(f'<rect x="164" y="98" width="100" height="64" rx="10" fill="{BG_DEEP}" stroke="{GOLD}" stroke-width="2"/>'
             f'<polygon points="176,161 190,161 172,176" fill="{GOLD}"/>')
    s.append(px(176, 112, 64, 5, CREAM_MUTED) + px(176, 124, 76, 5, CREAM_MUTED) + px(176, 136, 40, 5, CREAM_MUTED))
    s.append(f'<rect x="222" y="133" width="30" height="14" rx="3" fill="{GOLD}"/>'
             f'<text x="237" y="144" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{BG_DEEP}">[1]</text>')
    pts = [(196, 30), (226, 48), (254, 26), (242, 72), (210, 66)]
    s.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{PINK}" stroke-width="1.5" opacity=".55"/>')
    s.extend(px(x - 3, y - 3, 6, 6, PINK) for x, y in pts)
    return "".join(s)


def scene_gesture() -> str:
    s = [f'<rect x="28" y="22" width="224" height="166" rx="10" fill="#0F0C0B" stroke="{CREAM_DIM}" stroke-width="2"/>']
    for cx, cy, dx, dy in ((40, 34, 1, 1), (240, 34, -1, 1), (40, 176, 1, -1), (240, 176, -1, -1)):
        s.append(px(min(cx, cx + 14 * dx), cy - (3 if dy < 0 else 0), 14, 3, GOLD) + px(cx - (3 if dx < 0 else 0), min(cy, cy + 14 * dy), 3, 14, GOLD))
    s.append(f'<circle class="tw" cx="56" cy="48" r="4" fill="{PINK}"/>'
             f'<text x="66" y="52" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{CREAM_MUTED}">LIVE</text>')
    s.append('<polygon points="150,22 196,22 116,188 70,188" fill="#E699A8" opacity=".1"/>')
    skin = "#CDB59A"
    fingers = [(96, 112, 10, 28), (110, 62, 10, 44), (124, 52, 10, 54), (138, 58, 10, 48), (152, 74, 10, 34)]
    s.append(px(108, 100, 54, 50, skin) + px(118, 150, 34, 16, skin))
    for x, y, w, h in fingers:
        s.append(px(x, y, w, h, skin))
    tips = [(x + 5, y + 4) for x, y, _, _ in fingers]
    for tx, ty in tips:
        s.append(f'<line x1="{tx}" y1="{ty}" x2="135" y2="152" stroke="{PINK}" stroke-width="1.5" opacity=".75"/>')
    s.extend(px(tx - 3, ty - 3, 6, 6, PINK) for tx, ty in tips)
    s.append(px(132, 149, 6, 6, PINK))
    for x, y in ((206, 62), (70, 150), (214, 146), (62, 78)):
        s.append(f'<g class="tw" style="animation-delay:{(x % 7) * 0.4:.1f}s">{px(x - 4, y, 10, 2, GOLD)}{px(x, y - 4, 2, 10, GOLD)}</g>')
    return "".join(s)


def scene_fit() -> str:
    s = [px(20, 176, 240, 4, BORDER_WARM)]
    body = CREAM_MUTED
    s.append(px(72, 58, 18, 18, CREAM) + px(74, 78, 14, 36, body) + px(40, 86, 48, 8, body))
    s.append(px(80, 112, 34, 10, body) + px(106, 122, 10, 40, body) + px(106, 160, 22, 8, body))
    joints = [(81, 67), (81, 88), (42, 90), (81, 117), (112, 117), (111, 160)]
    s.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in joints[:3])}" fill="none" stroke="{GOLD}" stroke-width="1.5"/>')
    s.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in (joints[1], *joints[3:]))}" fill="none" stroke="{GOLD}" stroke-width="1.5"/>')
    s.extend(px(x - 3, y - 3, 6, 6, GOLD) for x, y in joints)
    s.append(px(26, 158, 6, 18, CARAMEL) + px(32, 165, 26, 4, CARAMEL) + px(58, 158, 6, 18, CARAMEL))
    s.append(f'<rect x="176" y="34" width="74" height="130" rx="9" fill="{BG_DEEP}" stroke="{CREAM_DIM}" stroke-width="2"/>')
    s.append(f'<text x="213" y="70" text-anchor="middle" font-family="{FONT_MONO}" font-size="18" font-weight="700" fill="{GOLD}">x12</text>')
    s.append(px(188, 84, 50, 6, BORDER_WARM) + px(188, 84, 34, 6, PINK))
    heart = ["11.11", "11111", ".111.", "..1.."]
    for i in range(3):
        s.append(bitmap(heart, 189 + i * 17, 104, 2, {"1": PINK if i < 2 else BORDER_WARM}))
    s.append(px(188, 128, 50, 4, CREAM_DIM) + px(188, 138, 36, 4, CREAM_DIM))
    return "".join(s)


def scene_passport() -> str:
    s = [px(26, 34, 96, 132, "#E6DAC6"), px(26, 34, 96, 16, CARAMEL, 0.55)]
    for y in range(50, 166, 16):
        s.append(px(26, y, 96, 1, "#9C8B76"))
    for x in (54, 88):
        s.append(px(x, 34, 1, 132, "#9C8B76"))
    s.append(f'<rect class="scan" x="20" y="36" width="108" height="3" fill="{GOLD}"/>')
    for i in range(3):
        s.append(f'<polygon points="{134 + i * 9},92 {140 + i * 9},100 {134 + i * 9},108" fill="{GOLD}" opacity="{0.4 + i * 0.3:.1f}"/>')
    s.append(f'<rect x="166" y="36" width="90" height="128" rx="6" fill="#8A5A35"/>' + px(166, 36, 8, 128, "#6E4428"))
    s.append(f'<circle cx="215" cy="88" r="24" fill="none" stroke="{GOLD}" stroke-width="2"/>')
    leaf = ["...11", "..111", ".111.", "111..", "1...."]
    s.append(bitmap(leaf, 203, 76, 5, {"1": "#86CC7F"}))
    s.append(f'<text x="215" y="138" text-anchor="middle" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="{GOLD}">CO2</text>')
    s.append(px(190, 148, 50, 3, GOLD, 0.6))
    return "".join(s)


def scene_cafe() -> str:
    zig = " ".join(f"{188 - i * 8},{170 if i % 2 == 0 else 162}" for i in range(13))
    s = [f'<polygon points="92,18 188,18 {zig} 92,170" fill="{CREAM}"/>', px(108, 30, 64, 8, CARAMEL)]
    for i in range(5):
        y = 50 + i * 14
        s.append(px(104, y, 48, 5, CREAM_DIM) + px(162, y, 16, 5, CREAM_DIM))
    for x in range(104, 180, 8):
        s.append(px(x, 124, 4, 2, CREAM_DIM))
    s.append(px(104, 134, 40, 8, BG_DEEP) + px(156, 134, 22, 8, PINK))
    s.append(bitmap(CHAI_ICON, 22, 118, 5, {"1": CREAM, "2": CARAMEL}))
    s.append(f'<path d="M206 152 a26 26 0 0 1 52 0 z" fill="{GOLD}"/>' + px(200, 152, 64, 6, CARAMEL) + px(228, 120, 8, 6, GOLD))
    return "".join(s)


CARD_SCENES = {
    "free-rag-document-chat": scene_rag,
    "gesturefx-live": scene_gesture,
    "fittgame-app": scene_fit,
    "amp-gen-material-passport": scene_passport,
    "cafeteria-food-order-system": scene_cafe,
}


def render_project_card(project: dict) -> str:
    W, H = 960, 250
    slug = project["slug"]
    doc = Svg(W, H, f'{project["title"]} — {project["status"]}: {project["summary"]}')
    doc.css += [TWINKLE_CSS, ".scan{animation:sc 3s ease-in-out infinite alternate}@keyframes sc{to{transform:translateY(124px)}}"]
    accent = PINK if project.get("accent") else GOLD
    words = project["title"].split()
    parts: list[Part] = [(" ".join(words[:-1]) + " ", "regular", CREAM), (words[-1], "italic", accent)]
    b = [f'<rect width="{W}" height="{H}" fill="{BG_CARD}"/>',
         f'<rect x="20" y="20" width="280" height="210" rx="14" fill="{BG_PANEL}"/>',
         f'<g transform="translate(20 20)" clip-path="url(#scene)" shape-rendering="crispEdges">{CARD_SCENES[slug]()}</g>',
         oval_label(f'No. {project["index"]}  ·  {project["status"].upper()}', 336, 48, accent, anchor="start")[0],
         spaced("VIEW REPO  ↗", 930, 53, 12, CREAM_DIM, ls=3, anchor="end"),
         serif_line(doc, parts, 336, 130, 58, anchor="start", max_w=594, shadow="#0A0807"),
         f'<text x="336" y="170" font-family="{FONT_UI}" font-size="20" fill="{CREAM_MUTED}">{escape(CARD_TAGLINES.get(slug, ""))}</text>']
    x = 336
    for tech in project["stack"]:
        label = tech.upper()
        w = len(label) * (12 * 0.68 + 1.6) + 26
        b.append(f'<rect x="{x}" y="190" width="{w:.0f}" height="30" rx="15" fill="{BG_PANEL}" stroke="{BORDER_WARM}" stroke-width="1.2"/>'
                 + spaced(label, x + w / 2, 210, 12, CREAM, ls=1.6))
        x += w + 10
    defs = '<clipPath id="scene"><rect width="280" height="210" rx="14"/></clipPath>'
    filename = f"project-{slug}.svg"
    write_svg(filename, doc.render("".join(b), defs))
    return filename


def render_projects(projects: list[dict]) -> list[str]:
    doc = Svg(960, 200, "Projects: selected work, five builds.")
    doc.css.append(TWINKLE_CSS)
    body = (f'<rect width="960" height="200" fill="{BG_DEEP}"/>'
            + twinkle_stars(random.Random(5), 18, 30, 930, 14, 186)
            + section_heading(doc, "PROJECTS", [("Selected ", "regular", CREAM), ("work", "italic", GOLD)],
                              f"{len(projects)} BUILDS  ·  TAP A CARD TO OPEN ITS REPO"))
    write_svg("projects.svg", doc.render(body))
    return ["projects.svg", *[render_project_card(p) for p in projects]]


# ---------------------------------------------------------------------------
# Roadmap, commits helix, game, footer
# ---------------------------------------------------------------------------
def render_roadmap(roadmap: dict) -> None:
    items = roadmap.get("items", [])[:6]
    W, H = 960, 206 + max(len(items), 1) * 76 + 18
    doc = Svg(W, H, "Building next: roadmap ideas ranked by thumbs-up votes on open roadmap issues.")
    b = [f'<rect width="{W}" height="{H}" fill="{BG_DEEP}"/>',
         section_heading(doc, "ROADMAP", [("Building ", "regular", CREAM), ("next", "italic", GOLD)],
                         "RANKED BY THUMBS-UP ON OPEN ROADMAP ISSUES")]
    for i, item in enumerate(items):
        y = 206 + i * 76
        title = item.get("title", "")
        title = title if len(title) <= 52 else title[:51] + "…"
        status = str(item.get("status", "")).upper()
        b.append(f'<rect x="60" y="{y}" width="840" height="64" rx="14" fill="{BG_PANEL}" stroke="{BORDER}" stroke-width="1.2"/>')
        b.append(serif_line(doc, [(f"{i + 1:02d}", "italic", GOLD)], 86, y + 45, 36, anchor="start"))
        b.append(f'<text x="150" y="{y + 30}" font-family="{FONT_UI}" font-size="19" font-weight="600" fill="{CREAM}">{escape(title)}</text>')
        b.append(spaced(str(item.get("category", "")).upper(), 150, y + 50, 10, CREAM_DIM, ls=3, anchor="start"))
        cw = len(status) * (11 * 0.7 + 2) + 24
        b.append(f'<rect x="{770 - cw:.0f}" y="{y + 18}" width="{cw:.0f}" height="28" rx="14" fill="none" stroke="{CARAMEL}" stroke-width="1.2"/>'
                 + spaced(status, 770 - cw / 2, y + 36, 11, CARAMEL, ls=2))
        b.append('<g shape-rendering="crispEdges">' + bitmap(["..1..", ".111.", "11111"], 800, y + 26, 3, {"1": GOLD}) + "</g>")
        b.append(f'<text x="876" y="{y + 39}" text-anchor="end" font-family="{FONT_MONO}" font-size="17" font-weight="700" fill="{CREAM}">{int(item.get("votes", 0))}</text>')
    write_svg("roadmap.svg", doc.render("".join(b)))


def render_contributions(contrib: dict) -> None:
    weeks = contrib.get("weeks", [])
    W, H = 960, 452
    doc = Svg(W, H, f'A year of commits for {contrib.get("username", "")}: {contrib.get("total_contributions", 0)} '
                    f'contributions across {contrib.get("active_weeks", 0)} active weeks, drawn as a glowing helix.')
    doc.css.append(GLOW_CSS)
    defs = '<filter id="soft" x="-5%" y="-30%" width="110%" height="160%"><feGaussianBlur stdDeviation="4"/></filter>'
    b = [f'<rect width="{W}" height="{H}" fill="{BG_DEEP}"/>',
         section_heading(doc, "COMMITS", [("A year of ", "regular", CREAM), ("commits", "italic", GOLD)],
                         f'{contrib.get("total_contributions", 0)} CONTRIBUTIONS  ·  {contrib.get("active_weeks", 0)} ACTIVE WEEKS  ·  UPDATED NIGHTLY')]
    n = max(len(weeks), 2)
    cy, amp, x0, span = 296, 56, 70, 820
    top, bottom, rungs, labels = [], [], [], []
    seen_month = None
    for i, week in enumerate(weeks):
        x = x0 + i * span / (n - 1)
        s = math.sin(i * 2 * math.pi / 18)
        y1, y2 = cy + amp * s, cy - amp * s
        top.append((x, y1, math.cos(i * 2 * math.pi / 18)))
        bottom.append((x, y2, -math.cos(i * 2 * math.pi / 18)))
        level = max(0, min(4, int(week.get("level", 0))))
        rungs.append(f'<path d="M{x:.0f} {y1:.0f}V{y2:.0f}" stroke="{CONTRIB_COLORS[level]}"'
                     + (' opacity=".45"/>' if level == 0 else "/>"))
        if week.get("label") != seen_month and i < n - 2:
            seen_month = week.get("label")
            labels.append(spaced(str(seen_month).upper(), x, 394, 10, CREAM_DIM, ls=2.5, anchor="start"))
    def strand(points: list, color: str) -> str:
        pts = " ".join(f"{x:.0f},{y:.0f}" for x, y, _ in points)
        return (f'<polyline class="glow" points="{pts}" fill="none" stroke="{color}" stroke-width="9" opacity=".55" filter="url(#soft)"/>'
                f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>')
    b.append(strand(top, CARAMEL) + strand(bottom, PINK))
    b.append('<g stroke-width="5" stroke-linecap="round">' + "".join(rungs) + "</g>")
    for points, color in ((top, GOLD), (bottom, PINK)):
        for x, y, depth in points:
            b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{2.2 + 1.6 * max(depth, 0):.1f}" fill="{color}" opacity="{0.55 + 0.45 * max(depth, 0):.1f}"/>')
    b.extend(labels)
    b.append(spaced("QUIET", 742, 428, 10, CREAM_DIM, ls=2.5, anchor="end"))
    for i, color in enumerate(CONTRIB_COLORS):
        b.append(px(752 + i * 18, 418, 12, 12, color))
    b.append(spaced("BUSY", 852, 428, 10, CREAM_DIM, ls=2.5, anchor="start"))
    write_svg("contributions.svg", doc.render("".join(b), defs))


def render_game(game: dict) -> None:
    W, H = 960, 492
    current = str(game.get("current_move", "CHAI")).upper()
    tallies = game.get("tallies", {})
    doc = Svg(W, H, f'CHAI CODE SHIP game board. Move to beat: {current}. Round {game.get("rounds", 0)}: '
                    f'{game.get("last_outcome", "")}.')
    doc.css += [GLOW_CSS, STEAM_CSS]
    defs = '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="10"/></filter>'
    b = [f'<rect width="{W}" height="{H}" fill="{BG_DEEP}"/>',
         section_heading(doc, "PLAY", [("Chai, code, ", "regular", CREAM), ("ship", "italic", GOLD)],
                         "CHAI BEATS CODE  ·  CODE BEATS SHIP  ·  SHIP BEATS CHAI")]
    icons = {
        "CHAI": (CHAI_ICON, {"1": CREAM, "2": CARAMEL}),
        "CODE": (code_icon(), {"1": CREAM, "3": PINK}),
        "SHIP": (SHIP_ICON, {"1": CREAM, "2": PINK, "3": GOLD}),
    }
    tw, th, y = 250, 196, 210
    for i, move in enumerate(("CHAI", "CODE", "SHIP")):
        x = 70 + i * 285
        live = move == current
        if live:
            b.append(f'<rect class="glow" x="{x}" y="{y}" width="{tw}" height="{th}" rx="16" fill="{GOLD}" opacity=".35" filter="url(#soft)"/>')
        b.append(f'<rect x="{x}" y="{y + 10}" width="{tw}" height="{th}" rx="16" fill="#0A0807"/>'
                 f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="16" fill="{"#2B211B" if live else BG_PANEL}" '
                 f'stroke="{GOLD if live else BORDER_WARM}" stroke-width="{3 if live else 2}"/>'
                 + px(x + 16, y + 8, tw - 32, 3, "#3A2E26"))
        rows, colors = icons[move]
        s = 6
        b.append('<g shape-rendering="crispEdges">'
                 + bitmap(rows, x + tw / 2 - len(rows[0]) * s / 2, y + 96 - len(rows) * s, s, colors) + "</g>")
        b.append(serif_line(doc, [(move.capitalize(), "italic" if live else "regular", GOLD if live else CREAM)],
                            x + tw / 2, y + 160, 48, shadow="#0A0807"))
        b.append(spaced("ON THE BOARD" if live else "TAP TO PLAY", x + tw / 2, y + 184, 10,
                        GOLD if live else CREAM_DIM, ls=3))
        if i < 2:
            cx = x + tw + 17
            b.append(f'<polygon points="{cx - 5},{y + 88} {cx + 5},{y + 98} {cx - 5},{y + 108}" fill="{CARAMEL}"/>')
    b.append(f'<text x="480" y="444" text-anchor="middle" font-family="{FONT_UI}" font-size="16" fill="{CREAM_MUTED}">'
             f'Round {int(game.get("rounds", 0))}  ·  {escape(str(game.get("last_outcome", "")))}</text>')
    tally = "  ·  ".join(f"{k} {int(tallies.get(k, 0))}" for k in ("CHAI", "CODE", "SHIP", "DRAW"))
    b.append(spaced(tally, 480, 472, 11, CREAM_DIM, ls=3.5))
    write_svg("game.svg", doc.render("".join(b), defs))


def render_footer() -> None:
    W, H = 960, 330
    doc = Svg(W, H, "Let's connect: Mohammad Mujtaba Yasin on LinkedIn.")
    doc.css += [TWINKLE_CSS, STEAM_CSS]
    b = [f'<rect width="{W}" height="{H}" fill="{BG_DEEP}"/>',
         twinkle_stars(random.Random(7), 26, 30, 930, 14, 300),
         oval_label("LINKEDIN", 480, 50, GOLD)[0],
         serif_line(doc, [("Let’s ", "regular", CREAM), ("connect", "italic", GOLD)], 480, 160, 100, max_w=860, shadow="#0A0807"),
         spaced("MOHAMMAD MUJTABA YASIN", 480, 202, 14, GOLD, ls=7),
         f'<text x="480" y="230" text-anchor="middle" font-family="{FONT_UI}" font-size="14" fill="{CREAM_DIM}">'
         "linkedin.com/in/mohammad-mujtaba-yasin-sh1947</text>",
         px(330, 250, 300, 1, BORDER_WARM),
         spaced("THANKS FOR SCROLLING  ·  FIN", 480, 284, 11, CARAMEL, ls=5),
         '<g shape-rendering="crispEdges">' + bitmap(CHAI_ICON[3:], 70, 252, 5, {"1": CREAM, "2": CARAMEL}) + "</g>",
         steam([80, 92, 104], 246)]
    write_svg("footer.svg", doc.render("".join(b)))


def main() -> None:
    projects = load_json("projects.json")
    roadmap = load_json("roadmap.json")
    contrib = load_json("contributions.json")
    game = load_json("game.json")

    render_hero(contrib)
    project_files = render_projects(projects)
    render_roadmap(roadmap)
    render_contributions(contrib)
    render_game(game)
    render_footer()

    all_files = ["hero.svg", *project_files, "roadmap.svg", "contributions.svg", "game.svg", "footer.svg"]
    print(f"Generated {len(all_files)} SVGs into {ASSETS_DIR}:")
    for fname in all_files:
        size = (ASSETS_DIR / fname).stat().st_size
        print(f"  - {fname} ({size} bytes)")


if __name__ == "__main__":
    main()
