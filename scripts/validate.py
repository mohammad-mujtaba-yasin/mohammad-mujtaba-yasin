"""Validate the GitHub profile README repository before pushing.

Checks:
- Required files, workflows, and issue templates exist
- All JSON files parse cleanly
- All SVG files are valid XML and compact in size
- All README local links and image paths resolve
- No placeholder tokens remain in repo files
- No private-looking email addresses or phone numbers appear in public files
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "README.md",
    "LICENSE",
    ".gitignore",
    "data/projects.json",
    "data/roadmap.json",
    "data/contributions.json",
    "data/game.json",
    "scripts/generate_assets.py",
    "scripts/update_data.py",
    "scripts/play_game.py",
    "scripts/validate.py",
    ".github/workflows/update-profile.yml",
    ".github/workflows/play-game.yml",
    ".github/ISSUE_TEMPLATE/play-move.yml",
    ".github/ISSUE_TEMPLATE/roadmap-idea.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
]

MAX_SVG_BYTES = 60_000
MAX_TOTAL_ASSETS_BYTES = 250_000

PLACEHOLDER_PATTERNS = [
    r"\[PASTE[^\]]*\]",
    r"\bTODO\b",
    r"\bTBD\b",
    r"\blorem ipsum\b",
    r"example\.com",
    r"your-username",
    r"your_email",
]

# Simple privacy detectors (avoid flagging harmless dates/versions/hex IDs)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+91[\s-]?\d{10}|\b\d{3}[\s-]\d{3}[\s-]\d{4}\b|\b[6-9]\d{9}\b)")

ALLOWED_EMAILS = {"41898282+github-actions[bot]@users.noreply.github.com"}


def check_required(errors: list[str]) -> None:
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"Missing required file: {rel}")


def check_json(errors: list[str]) -> None:
    for path in sorted((ROOT / "data").glob("*.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON {path.relative_to(ROOT)}: {exc}")


def check_svgs(errors: list[str]) -> None:
    assets_dir = ROOT / "assets"
    if not assets_dir.is_dir():
        errors.append("Missing assets/ directory")
        return

    svgs = sorted(assets_dir.glob("*.svg"))
    if not svgs:
        errors.append("No SVG files found in assets/")
        return

    total_bytes = 0
    for svg in svgs:
        size = svg.stat().st_size
        total_bytes += size
        if size > MAX_SVG_BYTES:
            errors.append(f"SVG too large ({size} bytes > {MAX_SVG_BYTES}): {svg.name}")
        try:
            ET.parse(svg)
        except ET.ParseError as exc:
            errors.append(f"Invalid SVG XML in {svg.name}: {exc}")

    if total_bytes > MAX_TOTAL_ASSETS_BYTES:
        errors.append(f"Total SVG assets too large ({total_bytes} bytes > {MAX_TOTAL_ASSETS_BYTES})")


def check_readme_links(errors: list[str]) -> None:
    readme_path = ROOT / "README.md"
    if not readme_path.is_file():
        return
    text = readme_path.read_text(encoding="utf-8")

    if "data:image/" in text or "base64," in text:
        errors.append("README.md contains embedded base64 data")

    # Collect markdown image/link targets and HTML src/href targets
    targets: list[str] = []
    targets.extend(re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text))
    targets.extend(re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", text))
    targets.extend(re.findall(r'(?:src|href)="([^"]+)"', text))

    for raw in targets:
        t = raw.strip()
        if not t or t.startswith(("#", "http://", "https://", "mailto:")):
            continue
        clean = t.split("#", 1)[0].split("?", 1)[0]
        if clean and not (ROOT / clean).exists():
            errors.append(f"Broken local README reference: {t}")


def check_placeholders_and_privacy(errors: list[str]) -> None:
    scan_paths: list[Path] = [ROOT / "README.md"]
    if (ROOT / "HANDOFF.md").is_file():
        scan_paths.append(ROOT / "HANDOFF.md")
    scan_paths.extend(sorted((ROOT / "data").glob("*.json")))
    scan_paths.extend(sorted((ROOT / "assets").glob("*.svg")))

    for path in scan_paths:
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8")

        for pat in PLACEHOLDER_PATTERNS:
            m = re.search(pat, text, re.I)
            if m:
                errors.append(f"Placeholder text '{m.group(0)}' found in {rel}")

        for email in EMAIL_RE.findall(text):
            if email.lower() not in ALLOWED_EMAILS:
                errors.append(f"Private-looking email found in {rel}: {email}")

        # Avoid scanning SVG numeric coordinate noise; check text files & JSON
        if path.suffix in {".md", ".json"}:
            for phone in PHONE_RE.findall(text):
                errors.append(f"Phone-like number found in {rel}: {phone}")


def main() -> int:
    errors: list[str] = []
    check_required(errors)
    check_json(errors)
    check_svgs(errors)
    check_readme_links(errors)
    check_placeholders_and_privacy(errors)

    if errors:
        print("VALIDATION FAILED:")
        for err in errors:
            print(f"  [ERROR] {err}")
        return 1

    svg_count = len(list((ROOT / "assets").glob("*.svg")))
    total_kb = sum(p.stat().st_size for p in (ROOT / "assets").glob("*.svg")) / 1024
    print(f"VALIDATION PASSED: {len(REQUIRED_FILES)} required files OK, {svg_count} valid SVGs ({total_kb:.1f} KB total).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
