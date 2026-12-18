"""Generate original local SVG assets for the GitHub profile README.

Uses Python standard library only. Reads data/*.json and writes assets/*.svg.
"""

from __future__ import annotations

import json
import math
import textwrap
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
PIXEL_GLYPHS = {
    "Y": [
        "10001",
        "10001",
        "01010",
        "00100",
        "00100",
        "00100",
        "00100",
    ],
    "A": [
        "01110",
        "10001",
        "10001",
        "11111",
        "10001",
        "10001",
        "10001",
    ],
    "S": [
        "01111",
        "10000",
        "10000",
        "01110",
        "00001",
        "00001",
        "11110",
    ],
    "I": [
        "11111",
        "00100",
        "00100",
        "00100",
        "00100",
        "00100",
        "11111",
    ],
    "N": [
        "10001",
        "11001",
        "10101",
        "10011",
        "10001",
        "10001",
        "10001",
    ],
}


def load_json(name: str) -> dict | list:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def write_svg(name: str, content: str) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / name).write_text(content.strip() + "\n", encoding="utf-8")


def px(x: int, y: int, w: int, h: int, fill: str, opacity: float | None = None) -> str:
    op = f' fill-opacity="{opacity:.2f}"' if opacity is not None else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{op}/>'


def render_pixel_word(word: str, x0: int, y0: int, scale: int, fill: str, shadow: str | None = None) -> str:
    out: list[str] = []
    gap = scale * 2
    cx = x0
    for ch in word.upper():
        rows = PIXEL_GLYPHS.get(ch)
        if not rows:
            cx += scale * 4
            continue
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    if shadow:
                        out.append(px(cx + rx * scale + 3, y0 + ry * scale + 3, scale, scale, shadow))
                    out.append(px(cx + rx * scale, y0 + ry * scale, scale, scale, fill))
        cx += (len(rows[0]) * scale) + gap
    return "".join(out)


def render_hero(contrib: dict) -> None:
    total = int(contrib.get("total_contributions", 0))
    stage = max(1, min(4, int(contrib.get("activity_stage", 1))))

    lamp_alpha = {1: 0.10, 2: 0.14, 3: 0.18, 4: 0.22}[stage]
    lamp_bulb = {1: "#C99352", 2: "#D8A15E", 3: "#EAB875", 4: "#F4CE8E"}[stage]
    lamp_label = {1: "dim warm", 2: "warm", 3: "bright", 4: "glow"}[stage]

    # Pixel grid unit = 4px for crisp, authentic night-desk pixel art
    # Window on upper-left
    window_parts = [
        px(52, 40, 152, 136, "#100D0B"),
        px(56, 44, 144, 128, "#18131A"),
        # Horizon glow inside window
        px(56, 132, 144, 40, "#241A21"),
        px(56, 152, 144, 20, "#2E2120"),
        # Distant pixel skyline silhouettes
        px(60, 140, 22, 32, "#120E0D"),
        px(86, 128, 18, 44, "#120E0D"),
        px(108, 144, 26, 28, "#120E0D"),
        px(140, 134, 20, 38, "#120E0D"),
        px(164, 146, 32, 26, "#120E0D"),
        # Tiny lit apartment windows
        px(90, 136, 4, 4, CARAMEL, 0.7),
        px(96, 148, 4, 4, CREAM, 0.5),
        px(146, 144, 4, 4, CARAMEL, 0.6),
        px(68, 150, 4, 4, PINK, 0.45),
        # Crescent moon
        px(152, 60, 16, 16, CREAM),
        px(158, 56, 14, 16, "#18131A"),
        px(148, 64, 4, 8, CREAM),
        # Stars
        px(72, 64, 4, 4, CREAM, 0.85),
        px(104, 56, 4, 4, GOLD, 0.75),
        px(88, 88, 4, 4, CREAM, 0.55),
        px(124, 78, 4, 4, CREAM, 0.65),
        px(176, 92, 4, 4, PINK, 0.65),
        px(136, 104, 4, 4, CREAM, 0.45),
        px(70, 108, 4, 4, GOLD, 0.45),
        # Window mullions & sill
        px(126, 44, 4, 128, "#2A201B"),
        px(56, 106, 144, 4, "#2A201B"),
        px(48, 174, 160, 8, "#3E3028"),
        px(52, 36, 152, 4, "#3E3028"),
        px(48, 36, 4, 142, "#3E3028"),
        px(204, 36, 4, 142, "#3E3028"),
    ]

    # Small framed pixel art shelf accent on upper-right wall
    shelf_parts = [
        px(690, 88, 196, 8, "#3E3028"),
        px(698, 96, 8, 8, "#2A201B"),
        px(870, 96, 8, 8, "#2A201B"),
        # Books on shelf
        px(708, 52, 14, 36, "#5C4332"),
        px(724, 58, 12, 30, "#7D593D"),
        px(738, 48, 16, 40, "#3D4F40"),
        px(756, 56, 12, 32, "#8C5B66"),
        px(770, 60, 14, 28, "#4A3A30"),
        px(712, 60, 6, 4, CREAM, 0.55),
        px(742, 58, 8, 4, GOLD, 0.65),
        # Little pixel globe / trophy orb
        px(814, 76, 20, 12, "#3E3028"),
        px(820, 68, 8, 8, CARAMEL),
        px(816, 60, 16, 12, "#4B3A30"),
        px(820, 56, 8, 4, GOLD),
        # Tiny hanging ivy pixel dots on right corner
        px(860, 96, 4, 16, "#3F6F4A"),
        px(856, 108, 4, 12, "#5EA267"),
        px(864, 112, 4, 16, "#2F5038"),
    ]

    # Pixel-block YASIN sign centered on the dark espresso wall
    word_scale = 11
    # 5 letters * 5 + 4 gaps * 2 = 33 units wide -> 33 * 11 = 363px (centered at x=480.5)
    sign_x = 299
    sign_y = 66
    word_svg = (
        render_pixel_word("YASIN", sign_x, sign_y, word_scale, CREAM, shadow="#3D2B1F")
    )

    # Desk lamp on left
    lamp_parts = [
        # Soft warm light cone radiating onto desk and laptop
        f'<polygon points="154,196 196,196 376,274 78,274" fill="{GOLD}" fill-opacity="{lamp_alpha:.2f}"/>',
        f'<polygon points="160,196 190,196 290,268 118,268" fill="{CREAM}" fill-opacity="{lamp_alpha * 0.45:.2f}"/>',
        # Lamp base & articulated arm
        px(88, 258, 56, 8, "#3E3028"),
        px(96, 252, 40, 6, "#5B4434"),
        px(110, 206, 8, 46, "#6D5441"),
        px(110, 180, 12, 26, "#85674F"),
        px(118, 174, 48, 8, "#85674F"),
        px(158, 172, 16, 12, "#5B4434"),
        # Shade & glowing bulb
        px(146, 184, 52, 8, CARAMEL),
        px(140, 190, 64, 8, "#B47D3E"),
        px(154, 196, 36, 6, lamp_bulb),
        px(164, 196, 16, 4, CREAM, 0.8),
    ]

    # Open laptop center-left showing pixel code
    laptop_parts = [
        # Screen outer lid & bezel
        px(292, 186, 208, 122, "#0E0B09"),
        px(296, 190, 200, 114, "#1E1714"),
        px(302, 196, 188, 98, "#14100E"),
        # Tiny camera dot & top editor tab bar
        px(394, 192, 4, 2, "#5B4434"),
        px(302, 196, 188, 10, "#241B17"),
        px(306, 199, 4, 4, PINK),
        px(314, 199, 4, 4, CARAMEL),
        px(322, 199, 4, 4, "#5EA267"),
        px(334, 200, 42, 3, CREAM_DIM),
        # Pixel code lines inside screen
        px(312, 214, 26, 4, PINK),
        px(344, 214, 48, 4, CREAM),
        px(398, 214, 22, 4, CARAMEL),
        px(322, 226, 38, 4, CREAM_MUTED),
        px(366, 226, 60, 4, GOLD),
        px(322, 238, 52, 4, "#86CC7F"),
        px(380, 238, 30, 4, CREAM),
        px(322, 250, 28, 4, CARAMEL),
        px(356, 250, 68, 4, CREAM_MUTED),
        px(332, 262, 44, 4, CREAM),
        px(382, 262, 18, 4, PINK),
        px(312, 274, 34, 4, CARAMEL),
        px(352, 274, 8, 6, PINK),  # active cursor block
        # Subtle screen glow reflection
        px(302, 196, 188, 98, GOLD, 0.03),
        # Laptop keyboard base & trackpad notch
        px(270, 304, 252, 10, "#46372E"),
        px(264, 310, 264, 8, "#2F241E"),
        px(372, 304, 48, 4, "#614D40"),
        # Keys shimmer
        px(286, 306, 16, 2, "#614D40"),
        px(306, 306, 16, 2, "#614D40"),
        px(326, 306, 16, 2, "#614D40"),
        px(444, 306, 16, 2, "#614D40"),
        px(464, 306, 16, 2, "#614D40"),
        px(484, 306, 16, 2, "#614D40"),
    ]

    # Steaming pixel chai cup right beside the laptop
    chai_parts = [
        # Steam wisps
        px(546, 256, 4, 10, CREAM, 0.45),
        px(554, 248, 4, 12, CREAM, 0.35),
        px(562, 258, 4, 8, CREAM, 0.40),
        # Saucer & cup
        px(538, 308, 40, 4, "#5B4434"),
        px(542, 278, 32, 30, CREAM),
        px(546, 282, 24, 6, CARAMEL),
        px(542, 302, 32, 6, "#D8C8B4"),
        # Cup handle
        px(574, 284, 8, 4, CREAM),
        px(578, 288, 4, 10, CREAM),
        px(574, 298, 8, 4, CREAM),
    ]

    # Smartphone on stand showing an NFC menu card (with single soft pink accent wave)
    phone_parts = [
        # Stand base & angled support
        px(622, 308, 64, 6, "#3E3028"),
        px(644, 294, 20, 14, "#4E3C32"),
        # Phone chassis
        px(616, 206, 76, 94, "#0F0C0A"),
        px(620, 210, 68, 86, "#1E1815"),
        # Dynamic notch
        px(644, 214, 20, 4, "#0F0C0A"),
        # Soft pink NFC tap icon + arcs
        px(650, 226, 8, 8, PINK),
        px(644, 228, 3, 6, PINK, 0.8),
        px(661, 228, 3, 6, PINK, 0.8),
        px(639, 225, 3, 12, PINK, 0.45),
        px(666, 225, 3, 12, PINK, 0.45),
        # "NFC MENU" tiny header bar & menu rows
        px(630, 242, 48, 5, CARAMEL),
        px(628, 254, 34, 4, CREAM),
        px(666, 254, 14, 4, GOLD),
        px(628, 264, 38, 4, CREAM_MUTED),
        px(670, 264, 10, 4, GOLD),
        px(628, 274, 30, 4, CREAM_MUTED),
        px(664, 274, 16, 4, GOLD),
        # Tiny bottom button bar
        px(640, 286, 28, 4, CREAM, 0.35),
    ]

    # Small potted plant on right — foliage subtly grows with GitHub activity stage (1..4)
    plant_parts = [
        # Terracotta/caramel pot
        px(776, 272, 64, 10, "#B87A4B"),
        px(782, 282, 52, 30, "#965E39"),
        px(786, 286, 12, 20, "#B87A4B", 0.5),
        # Soil line
        px(782, 270, 52, 4, "#2C1E17"),
        # Stage 1 core stem & leaves (always present)
        px(806, 248, 6, 22, "#3F6F4A"),
        px(792, 244, 14, 10, "#5EA267"),
        px(812, 240, 16, 10, "#4E8A58"),
    ]
    if stage >= 2:
        plant_parts.extend([
            px(806, 228, 6, 22, "#3F6F4A"),
            px(788, 224, 18, 10, "#5EA267"),
            px(812, 220, 18, 10, "#6EB675"),
        ])
    if stage >= 3:
        plant_parts.extend([
            px(806, 210, 6, 20, "#3F6F4A"),
            px(794, 206, 14, 8, "#72BA78"),
            px(812, 202, 16, 8, "#86CC7F"),
        ])
    if stage >= 4:
        plant_parts.extend([
            px(802, 194, 14, 12, "#86CC7F"),
            px(806, 186, 8, 8, PINK),  # tiny bloom only at peak stage
        ])

    # Desk edge and subtle warm grain strip
    desk_parts = [
        px(0, 274, 960, 8, SURFACE_DESK_TOP),
        px(0, 282, 960, 44, SURFACE_DESK),
        px(0, 326, 960, 34, "#1A1310"),
        # Subtle desk front edge highlight
        px(0, 282, 960, 2, "#4F3B2E"),
        # Tiny LED strip under desk lip (subtle caramel/pink accent)
        px(120, 325, 220, 2, CARAMEL, 0.45),
        px(620, 325, 80, 2, PINK, 0.45),
    ]

    status_text = f"lamp: {lamp_label} · plant: {stage}/4 · {total} commits/yr"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 360" width="960" height="360" role="img" aria-label="Pixel-art night desk hero for Mohammad Mujtaba Yasin featuring YASIN wall sign, desk lamp, laptop with code, steaming chai, phone showing an NFC menu, and an activity-reactive potted plant.">
  <defs>
    <linearGradient id="wallGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#140F0D"/>
      <stop offset="100%" stop-color="#201814"/>
    </linearGradient>
    <radialGradient id="signGlow" cx="50%" cy="32%" r="36%">
      <stop offset="0%" stop-color="{CARAMEL}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{CARAMEL}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect width="960" height="360" rx="14" fill="url(#wallGrad)"/>
  <rect width="960" height="360" rx="14" fill="url(#signGlow)"/>

  <g shape-rendering="crispEdges">
    {''.join(window_parts)}
    {''.join(shelf_parts)}
    {''.join(desk_parts)}
    {''.join(lamp_parts)}
    {word_svg}
    {''.join(laptop_parts)}
    {''.join(chai_parts)}
    {''.join(phone_parts)}
    {''.join(plant_parts)}
  </g>

  <text x="480" y="168" text-anchor="middle" fill="{CREAM_MUTED}" font-family="{FONT_MONO}" font-size="12" letter-spacing="2.4">MOHAMMAD MUJTABA YASIN · B.TECH CSE · AI/ML &amp; FULL-STACK</text>

  <text x="28" y="347" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="11">aurangabad, india · espresso desk</text>
  <text x="932" y="347" text-anchor="end" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="11">{escape(status_text)}</text>

  <rect x="0.75" y="0.75" width="958.5" height="358.5" rx="13.5" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
</svg>"""
    write_svg("hero.svg", svg)


def render_project_card(project: dict) -> str:
    idx = escape(str(project.get("index", "01")))
    title = escape(str(project.get("title", "Project")))
    status = escape(str(project.get("status", "Project")))
    accent = bool(project.get("accent", False))
    raw_summary = str(project.get("summary", ""))
    lines = textwrap.wrap(raw_summary, width=48)[:3]
    stack = [str(s) for s in project.get("stack", [])[:4]]

    badge_stroke = PINK if accent else BORDER_WARM
    badge_dot = PINK if accent else CARAMEL
    badge_w = max(62, len(str(project.get("status", "Project"))) * 7 + 26)
    badge_x = 416 - badge_w

    summary_svg = []
    for i, line in enumerate(lines):
        summary_svg.append(
            f'<text x="24" y="{94 + i * 20}" fill="{CREAM_MUTED}" font-family="{FONT_UI}" font-size="13">{escape(line)}</text>'
        )

    pills_svg = []
    px_x = 24
    for tag in stack:
        tw = max(46, len(tag) * 7 + 16)
        if px_x + tw > 348:
            break
        pills_svg.append(
            f'<rect x="{px_x}" y="152" width="{tw}" height="24" rx="5" fill="{BG_PANEL}" stroke="{BORDER}" stroke-width="1"/>'
            f'<text x="{px_x + tw / 2:.1f}" y="168" text-anchor="middle" fill="{CREAM}" font-family="{FONT_MONO}" font-size="10.5">{escape(tag)}</text>'
        )
        px_x += tw + 7

    aria = f"{project.get('title', 'Project')} — {project.get('status', 'Project')}: {raw_summary}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 196" width="440" height="196" role="img" aria-label="{escape(aria)}">
  <rect width="440" height="196" rx="12" fill="{BG_CARD}"/>
  <rect x="0.75" y="0.75" width="438.5" height="194.5" rx="11.5" fill="none" stroke="{BORDER}" stroke-width="1.5"/>

  <rect x="24" y="22" width="26" height="22" rx="4" fill="{BG_PANEL}" stroke="{BORDER_WARM}" stroke-width="1"/>
  <text x="37" y="37" text-anchor="middle" fill="{CARAMEL}" font-family="{FONT_MONO}" font-size="11" font-weight="600">{idx}</text>

  <rect x="{badge_x}" y="22" width="{badge_w}" height="22" rx="11" fill="{BG_PANEL}" stroke="{badge_stroke}" stroke-width="1"/>
  <circle cx="{badge_x + 12}" cy="33" r="3" fill="{badge_dot}"/>
  <text x="{badge_x + 21}" y="37" fill="{CREAM}" font-family="{FONT_MONO}" font-size="10">{status}</text>

  <text x="24" y="68" fill="{CREAM}" font-family="{FONT_UI}" font-size="19" font-weight="700">{title}</text>

  {''.join(summary_svg)}

  {''.join(pills_svg)}
  <text x="416" y="168" text-anchor="end" fill="{CARAMEL}" font-family="{FONT_MONO}" font-size="11">repo →</text>
</svg>"""


def render_projects(projects: list[dict]) -> list[str]:
    written: list[str] = []
    for project in projects[:5]:
        slug = str(project["slug"])
        fname = f"project-{slug}.svg"
        write_svg(fname, render_project_card(project))
        written.append(fname)
    return written


def render_roadmap(roadmap: dict) -> None:
    items = list(roadmap.get("items", []))[:6]
    source = str(roadmap.get("source", "fallback"))
    updated = escape(str(roadmap.get("updated_at", "")))

    row_h = 46
    top_pad = 64
    bottom_pad = 42
    height = max(180, top_pad + len(items) * row_h + bottom_pad)
    max_votes = max([int(it.get("votes", 0)) for it in items] + [1])

    rows_svg: list[str] = []
    for i, item in enumerate(items):
        y = top_pad + i * row_h
        title = escape(str(item.get("title", "Idea"))[:58])
        cat = escape(str(item.get("category", "General"))[:16])
        status = escape(str(item.get("status", "Queued"))[:14])
        votes = int(item.get("votes", 0))
        bar_w = int((votes / max_votes) * 140) if votes > 0 else 18
        dot_color = PINK if i == 0 and votes > 0 else CARAMEL

        rows_svg.append(
            f'<rect x="24" y="{y}" width="912" height="38" rx="8" fill="{BG_PANEL}" stroke="{BORDER}" stroke-width="1"/>'
            f'<text x="42" y="{y + 24}" fill="{CARAMEL}" font-family="{FONT_MONO}" font-size="12" font-weight="600">0{i + 1}</text>'
            f'<circle cx="72" cy="{y + 19}" r="3.5" fill="{dot_color}"/>'
            f'<text x="88" y="{y + 24}" fill="{CREAM}" font-family="{FONT_UI}" font-size="13.5" font-weight="600">{title}</text>'
            f'<rect x="556" y="{y + 9}" width="118" height="20" rx="4" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1"/>'
            f'<text x="615" y="{y + 23}" text-anchor="middle" fill="{CREAM_MUTED}" font-family="{FONT_MONO}" font-size="10">{cat}</text>'
            f'<text x="720" y="{y + 23}" text-anchor="middle" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">{status}</text>'
            f'<rect x="768" y="{y + 15}" width="104" height="8" rx="4" fill="{BG_DEEP}"/>'
            f'<rect x="768" y="{y + 15}" width="{max(8, int(bar_w * 0.74))}" height="8" rx="4" fill="{CARAMEL if votes > 0 else BORDER_WARM}"/>'
            f'<text x="920" y="{y + 24}" text-anchor="end" fill="{CREAM}" font-family="{FONT_MONO}" font-size="11.5">▲ {votes}</text>'
        )

    caption = (
        f"Live from open GitHub Issues labelled roadmap · updated {updated}"
        if source == "issues"
        else f"Default roadmap · open an issue labelled roadmap to vote or suggest · updated {updated}"
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" width="960" height="{height}" role="img" aria-label="Building next roadmap sorted by thumbs-up reactions from GitHub Issues.">
  <rect width="960" height="{height}" rx="14" fill="{BG_CARD}"/>
  <rect x="0.75" y="0.75" width="958.5" height="{height - 1.5}" rx="13.5" fill="none" stroke="{BORDER}" stroke-width="1.5"/>

  <text x="24" y="34" fill="{CREAM}" font-family="{FONT_UI}" font-size="15" font-weight="700">Building next</text>
  <text x="132" y="34" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="11">sorted by 👍 reactions</text>
  <text x="936" y="34" text-anchor="end" fill="{CARAMEL}" font-family="{FONT_MONO}" font-size="11">{len(items)} items</text>
  <line x1="24" y1="48" x2="936" y2="48" stroke="{BORDER}" stroke-width="1"/>

  {''.join(rows_svg)}

  <text x="24" y="{height - 16}" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10.5">{escape(caption)}</text>
</svg>"""
    write_svg("roadmap.svg", svg)


def render_contributions(contrib: dict) -> None:
    weeks = list(contrib.get("weeks", []))
    total = int(contrib.get("total_contributions", 0))
    active_weeks = int(contrib.get("active_weeks", 0))
    updated = escape(str(contrib.get("updated_at", "")))

    # Ensure 52 rungs so the helix/arc always looks balanced even with empty seed data
    if not weeks:
        weeks = [{"week_start": "", "label": "", "count": 0, "level": 0} for _ in range(52)]
    else:
        weeks = weeks[-53:]

    n = len(weeks)
    x_start = 48
    x_end = 912
    step = (x_end - x_start) / max(1, n - 1)
    mid_y = 126

    top_rail_pts: list[str] = []
    bot_rail_pts: list[str] = []
    rungs_svg: list[str] = []
    months_svg: list[str] = []
    seen_month = ""

    for i, wk in enumerate(weeks):
        x = x_start + i * step
        phase = (i / max(1, n - 1)) * math.pi * 2.0
        amp = 18 + 9 * math.sin(phase * 0.5)
        wave = math.sin(phase * 1.5 - 0.6)
        lvl = max(0, min(4, int(wk.get("level", 0))))
        count = int(wk.get("count", 0))
        color = CONTRIB_COLORS[lvl]

        # Gentle vertical extension when a week has more commits
        extra = lvl * 5
        y1 = mid_y - wave * amp - (10 + extra)
        y2 = mid_y + wave * amp + (10 + extra)
        top_y, bot_y = min(y1, y2), max(y1, y2)

        top_rail_pts.append(f"{x:.1f},{top_y:.1f}")
        bot_rail_pts.append(f"{x:.1f},{bot_y:.1f}")

        rung_w = 5 if lvl >= 3 else 4
        rungs_svg.append(
            f'<line x1="{x:.1f}" y1="{top_y:.1f}" x2="{x:.1f}" y2="{bot_y:.1f}" '
            f'stroke="{color}" stroke-width="{rung_w}" stroke-linecap="round">'
            f'<title>{escape(str(wk.get("week_start", f"week {i + 1}")))}: {count} contributions</title>'
            f'</line>'
            f'<circle cx="{x:.1f}" cy="{top_y:.1f}" r="{3.6 if lvl > 0 else 2.2}" fill="{color}"/>'
            f'<circle cx="{x:.1f}" cy="{bot_y:.1f}" r="{3.6 if lvl > 0 else 2.2}" fill="{color}"/>'
        )

        label = str(wk.get("label", ""))
        if label and label != seen_month and i < n - 2:
            seen_month = label
            months_svg.append(
                f'<text x="{x:.1f}" y="206" text-anchor="middle" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">{escape(label)}</text>'
            )

    top_path = "M " + " L ".join(top_rail_pts)
    bot_path = "M " + " L ".join(bot_rail_pts)

    legend_boxes = []
    for i, c in enumerate(CONTRIB_COLORS):
        legend_boxes.append(f'<rect x="{816 + i * 16}" y="220" width="12" height="10" rx="2" fill="{c}"/>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 248" width="960" height="248" role="img" aria-label="A year of GitHub contributions for mohammad-mujtaba-yasin shown as a weekly helix arc: {total} contributions across {active_weeks} active weeks.">
  <rect width="960" height="248" rx="14" fill="{BG_CARD}"/>
  <rect x="0.75" y="0.75" width="958.5" height="246.5" rx="13.5" fill="none" stroke="{BORDER}" stroke-width="1.5"/>

  <text x="24" y="34" fill="{CREAM}" font-family="{FONT_UI}" font-size="15" font-weight="700">A year of commits</text>
  <text x="168" y="34" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="11">one rung per week · greener = busier</text>
  <text x="936" y="34" text-anchor="end" fill="{GOLD}" font-family="{FONT_MONO}" font-size="12" font-weight="600">{total} contributions · {active_weeks} active wks</text>
  <line x1="24" y1="48" x2="936" y2="48" stroke="{BORDER}" stroke-width="1"/>

  <path d="{top_path}" fill="none" stroke="{BORDER_WARM}" stroke-width="1.2" stroke-opacity="0.75"/>
  <path d="{bot_path}" fill="none" stroke="{BORDER_WARM}" stroke-width="1.2" stroke-opacity="0.75"/>
  <line x1="34" y1="{mid_y}" x2="926" y2="{mid_y}" stroke="{BORDER}" stroke-width="1" stroke-dasharray="3 5"/>

  {''.join(rungs_svg)}
  {''.join(months_svg)}

  <text x="24" y="229" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10.5">updated {updated} · public calendar</text>
  <text x="808" y="229" text-anchor="end" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">less</text>
  {''.join(legend_boxes)}
  <text x="904" y="229" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">more</text>
</svg>"""
    write_svg("contributions.svg", svg)


def render_game(game: dict) -> None:
    rounds = int(game.get("rounds", 0))
    current_move = escape(str(game.get("current_move", "CHAI")).upper())
    last_player = escape(str(game.get("last_player", "desk-default")))
    last_outcome = escape(str(game.get("last_outcome", "Waiting for the first challenger")))
    tallies = game.get("tallies", {})
    c_chai = int(tallies.get("CHAI", 0))
    c_code = int(tallies.get("CODE", 0))
    c_ship = int(tallies.get("SHIP", 0))
    c_draw = int(tallies.get("DRAW", 0))

    nodes = [
        ("CHAI", 172, 102, current_move == "CHAI"),
        ("CODE", 98, 206, current_move == "CODE"),
        ("SHIP", 246, 206, current_move == "SHIP"),
    ]
    nodes_svg = []
    for label, cx, cy, active in nodes:
        stroke = PINK if active else BORDER_WARM
        fill = "#2B201C" if active else BG_PANEL
        text_col = GOLD if active else CREAM
        nodes_svg.append(
            f'<rect x="{cx - 46}" y="{cy - 22}" width="92" height="44" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="{2 if active else 1.2}"/>'
            f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" fill="{text_col}" font-family="{FONT_MONO}" font-size="14" font-weight="700" letter-spacing="1.2">{label}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 264" width="960" height="264" role="img" aria-label="CHAI CODE SHIP issue game board. Active move to beat is {current_move}. {rounds} rounds played.">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{CARAMEL}"/>
    </marker>
  </defs>

  <rect width="960" height="264" rx="14" fill="{BG_CARD}"/>
  <rect x="0.75" y="0.75" width="958.5" height="262.5" rx="13.5" fill="none" stroke="{BORDER}" stroke-width="1.5"/>

  <text x="24" y="34" fill="{CREAM}" font-family="{FONT_UI}" font-size="15" font-weight="700">CHAI · CODE · SHIP</text>
  <text x="192" y="34" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="11">community desk game via GitHub Issues</text>
  <text x="936" y="34" text-anchor="end" fill="{CARAMEL}" font-family="{FONT_MONO}" font-size="11">round #{rounds}</text>
  <line x1="24" y1="48" x2="936" y2="48" stroke="{BORDER}" stroke-width="1"/>

  <!-- Cycle triangle arrows: CHAI beats CODE, CODE beats SHIP, SHIP beats CHAI -->
  <line x1="142" y1="126" x2="114" y2="178" stroke="{CARAMEL}" stroke-width="1.8" marker-end="url(#arrow)"/>
  <line x1="148" y1="206" x2="196" y2="206" stroke="{CARAMEL}" stroke-width="1.8" marker-end="url(#arrow)"/>
  <line x1="230" y1="178" x2="202" y2="126" stroke="{CARAMEL}" stroke-width="1.8" marker-end="url(#arrow)"/>
  <text x="108" y="150" text-anchor="end" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="9.5">beats</text>
  <text x="172" y="223" text-anchor="middle" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="9.5">beats</text>
  <text x="236" y="150" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="9.5">beats</text>
  {''.join(nodes_svg)}

  <line x1="340" y1="68" x2="340" y2="240" stroke="{BORDER}" stroke-width="1"/>

  <!-- Live board panel -->
  <rect x="372" y="72" width="256" height="84" rx="10" fill="{BG_PANEL}" stroke="{BORDER_WARM}" stroke-width="1"/>
  <text x="392" y="96" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10.5">MOVE TO BEAT</text>
  <text x="392" y="132" fill="{PINK}" font-family="{FONT_MONO}" font-size="28" font-weight="700" letter-spacing="2">{current_move}</text>
  <text x="610" y="132" text-anchor="end" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10.5">by @{last_player[:16]}</text>

  <rect x="648" y="72" width="288" height="84" rx="10" fill="{BG_PANEL}" stroke="{BORDER}" stroke-width="1"/>
  <text x="668" y="96" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10.5">LATEST RESULT</text>
  <text x="668" y="124" fill="{CREAM}" font-family="{FONT_UI}" font-size="14" font-weight="600">{last_outcome[:34]}</text>
  <text x="668" y="144" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">open a play-game issue to take the next turn</text>

  <!-- Tally strip -->
  <rect x="372" y="174" width="132" height="58" rx="8" fill="{BG_PANEL}" stroke="{BORDER}" stroke-width="1"/>
  <text x="438" y="196" text-anchor="middle" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">CHAI WINS</text>
  <text x="438" y="220" text-anchor="middle" fill="{GOLD}" font-family="{FONT_MONO}" font-size="18" font-weight="700">{c_chai}</text>

  <rect x="516" y="174" width="132" height="58" rx="8" fill="{BG_PANEL}" stroke="{BORDER}" stroke-width="1"/>
  <text x="582" y="196" text-anchor="middle" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">CODE WINS</text>
  <text x="582" y="220" text-anchor="middle" fill="{GOLD}" font-family="{FONT_MONO}" font-size="18" font-weight="700">{c_code}</text>

  <rect x="660" y="174" width="132" height="58" rx="8" fill="{BG_PANEL}" stroke="{BORDER}" stroke-width="1"/>
  <text x="726" y="196" text-anchor="middle" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">SHIP WINS</text>
  <text x="726" y="220" text-anchor="middle" fill="{GOLD}" font-family="{FONT_MONO}" font-size="18" font-weight="700">{c_ship}</text>

  <rect x="804" y="174" width="132" height="58" rx="8" fill="{BG_PANEL}" stroke="{BORDER}" stroke-width="1"/>
  <text x="870" y="196" text-anchor="middle" fill="{CREAM_DIM}" font-family="{FONT_MONO}" font-size="10">DRAWS</text>
  <text x="870" y="220" text-anchor="middle" fill="{CREAM_MUTED}" font-family="{FONT_MONO}" font-size="18" font-weight="700">{c_draw}</text>
</svg>"""
    write_svg("game.svg", svg)


def render_footer() -> None:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 96" width="960" height="96" role="img" aria-label="Connect with Mohammad Mujtaba Yasin on LinkedIn.">
  <defs>
    <radialGradient id="footGlow" cx="8%" cy="50%" r="28%">
      <stop offset="0%" stop-color="{CARAMEL}" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="{CARAMEL}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect width="960" height="96" rx="14" fill="{BG_CARD}"/>
  <rect width="960" height="96" rx="14" fill="url(#footGlow)"/>
  <rect x="0.75" y="0.75" width="958.5" height="94.5" rx="13.5" fill="none" stroke="{BORDER}" stroke-width="1.5"/>

  <g shape-rendering="crispEdges">
    <rect x="28" y="32" width="32" height="32" rx="6" fill="{BG_PANEL}" stroke="{BORDER_WARM}" stroke-width="1.2"/>
    <rect x="37" y="46" width="4" height="10" fill="{CREAM}"/>
    <rect x="37" y="39" width="4" height="4" fill="{PINK}"/>
    <rect x="44" y="46" width="4" height="10" fill="{CREAM}"/>
    <rect x="48" y="46" width="5" height="4" fill="{CREAM}"/>
    <rect x="51" y="50" width="4" height="6" fill="{CREAM}"/>
  </g>

  <text x="76" y="44" fill="{CREAM}" font-family="{FONT_UI}" font-size="16" font-weight="700">Connect on LinkedIn</text>
  <text x="76" y="64" fill="{CREAM_MUTED}" font-family="{FONT_MONO}" font-size="11">Mohammad Mujtaba Yasin · B.Tech CSE · Aurangabad, Maharashtra, India</text>

  <rect x="772" y="30" width="160" height="36" rx="8" fill="{BG_PANEL}" stroke="{CARAMEL}" stroke-width="1.2"/>
  <text x="852" y="52" text-anchor="middle" fill="{GOLD}" font-family="{FONT_MONO}" font-size="12" font-weight="600">say hello →</text>
</svg>"""
    write_svg("footer.svg", svg)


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
