"""One-time helper: bake Fraunces display glyph outlines into data/display_glyphs.json.

Fraunces (Undercase Type, SIL Open Font License 1.1, see data/fonts/OFL-Fraunces.txt)
is instanced at Black weight, 144pt optical size, SOFT=100 and WONK=1 so the
generator can draw display text as plain SVG paths. GitHub renders README SVGs
without webfonts, so outlines are the only way every visitor sees the face.

Needs fontTools (dev only). The nightly workflow never runs this script:
    python scripts/build_display_glyphs.py Fraunces.ttf Fraunces-Italic.ttf
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "display_glyphs.json"
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789&.,'’-—·!?/"
AXES = {"wght": 900, "opsz": 144, "SOFT": 100, "WONK": 1}
UPM = 500  # outlines are stored at 500 units/em to keep paths short


def rvrn_map(font: TTFont) -> dict[str, str]:
    """Collect single substitutions from rvrn lookups (the WONK alternates)."""
    mapping: dict[str, str] = {}
    if "GSUB" not in font:
        return mapping
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup
    for rec in gsub.FeatureList.FeatureRecord:
        if rec.FeatureTag != "rvrn":
            continue
        for idx in rec.Feature.LookupListIndex:
            for sub in lookups[idx].SubTable:
                if hasattr(sub, "mapping"):
                    mapping.update(sub.mapping)
    return mapping


def kerning(font: TTFont, names: dict[str, str]) -> dict[str, int]:
    """Resolve GPOS pair kerning (format 1 and 2) for the baked character set."""
    by_glyph = {g: ch for ch, g in names.items()}
    kern: dict[str, int] = {}
    if "GPOS" not in font:
        return kern
    gpos = font["GPOS"].table
    for lookup in gpos.LookupList.Lookup:
        subtables = lookup.SubTable
        if lookup.LookupType == 9:
            subtables = [s.ExtSubTable for s in subtables]
        for st in subtables:
            if getattr(st, "LookupType", 2) != 2 and lookup.LookupType != 9:
                continue
            if not hasattr(st, "Coverage") or not hasattr(st, "Format"):
                continue
            firsts = [g for g in st.Coverage.glyphs if g in by_glyph]
            if st.Format == 1:
                for g1 in firsts:
                    pset = st.PairSet[st.Coverage.glyphs.index(g1)]
                    for rec in pset.PairValueRecord:
                        v = getattr(rec.Value1, "XAdvance", 0) if rec.Value1 else 0
                        if rec.SecondGlyph in by_glyph and v:
                            kern.setdefault(by_glyph[g1] + by_glyph[rec.SecondGlyph], v)
            elif st.Format == 2:
                c1 = st.ClassDef1.classDefs
                c2 = st.ClassDef2.classDefs
                for g1 in firsts:
                    row = st.Class1Record[c1.get(g1, 0)]
                    for g2, ch2 in by_glyph.items():
                        rec = row.Class2Record[c2.get(g2, 0)]
                        v = getattr(rec.Value1, "XAdvance", 0) if rec.Value1 else 0
                        if v:
                            kern.setdefault(by_glyph[g1] + ch2, v)
    return kern


def compact(d: str, scale: float) -> str:
    """Rescale an absolute path and rewrite it with relative commands (smaller SVGs)."""
    out: list[str] = []
    cx = cy = sx = sy = 0
    for cmd, args in re.findall(r"([MLQCZHV])([^MLQCZHV]*)", d):
        nums = [round(float(n) * scale) for n in re.findall(r"-?\d+(?:\.\d+)?", args)]
        if cmd == "Z":
            out.append("z")
            cx, cy = sx, sy
            continue
        if cmd == "H":
            nums, cmd = [v for n in nums for v in (n, cy)], "L"
        elif cmd == "V":
            nums, cmd = [v for n in nums for v in (cx, n)], "L"
        # Endpoint of each segment is the last pair; control points stay relative to the segment start.
        step = {"M": 2, "L": 2, "Q": 4, "C": 6}[cmd]
        for i in range(0, len(nums), step):
            seg = nums[i:i + step]
            out.append(cmd.lower() + " ".join(str(v - (cx if j % 2 == 0 else cy)) for j, v in enumerate(seg)).replace(" -", "-"))
            cx, cy = seg[-2], seg[-1]
            if cmd == "M":
                sx, sy = cx, cy
                cmd, step = "L", 2
    return "".join(out)


def bake(path: str) -> dict:
    vf = TTFont(path)
    axes = {a.axisTag for a in vf["fvar"].axes}
    font = instantiateVariableFont(vf, {k: v for k, v in AXES.items() if k in axes})
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    subs = rvrn_map(font)
    hmtx = font["hmtx"]
    k = UPM / font["head"].unitsPerEm
    glyphs = {}
    names = {ch: subs.get(cmap[ord(ch)], cmap[ord(ch)]) for ch in CHARS if ord(ch) in cmap}
    for ch, name in names.items():
        pen = SVGPathPen(gs, ntos=lambda n: str(round(n)))
        # Flip Y so paths are y-down like the rest of the SVG.
        gs[name].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
        glyphs[ch] = [round(hmtx[name][0] * k), compact(pen.getCommands(), k)]
    return {
        "upm": UPM,
        "cap": round(font["OS/2"].sCapHeight * k),
        "glyphs": glyphs,
        "kern": {pair: round(v * k) for pair, v in kerning(font, names).items()},
    }


def main() -> None:
    regular, italic = sys.argv[1], sys.argv[2]
    data = {
        "font": "Fraunces (SIL OFL 1.1) — Black, opsz 144, SOFT 100, WONK 1",
        "regular": bake(regular),
        "italic": bake(italic),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
