"""Refresh public contributions and roadmap JSON files safely.

Uses Python standard library only. On any fetch/parse error, preserves the
existing JSON file intact and exits cleanly without corrupting assets.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
USERNAME = "mohammad-mujtaba-yasin"
REPO = os.environ.get("GITHUB_REPOSITORY", f"{USERNAME}/{USERNAME}")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fetch_text(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> str:
    hdrs = {"User-Agent": "mohammad-mujtaba-yasin-profile-updater"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def parse_contributions_html(html: str) -> dict:
    # Map component id -> tooltip count
    tooltip_counts: dict[str, int] = {}
    for cid, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(.*?)</tool-tip>', html, re.S):
        clean = re.sub(r"<[^>]+>", "", text).strip()
        if clean.lower().startswith("no contribution"):
            tooltip_counts[cid] = 0
        else:
            m = re.match(r"(\d[\d,]*)\s+contribution", clean, re.I)
            tooltip_counts[cid] = int(m.group(1).replace(",", "")) if m else 0

    days: list[tuple[dt.date, int, int, int]] = []
    for tag in re.findall(r'<td[^>]*class="ContributionCalendar-day"[^>]*>', html):
        m_date = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        m_lvl = re.search(r'data-level="([0-4])"', tag)
        m_ix = re.search(r'data-ix="(\d+)"', tag)
        m_id = re.search(r'id="([^"]+)"', tag)
        if not (m_date and m_lvl and m_ix):
            continue
        date_val = dt.date.fromisoformat(m_date.group(1))
        lvl = int(m_lvl.group(1))
        ix = int(m_ix.group(1))
        count = tooltip_counts.get(m_id.group(1), 0) if m_id else 0
        days.append((date_val, ix, count, lvl))

    if len(days) < 100:
        raise ValueError(f"Unexpectedly small calendar payload ({len(days)} days)")

    by_week: dict[int, list[tuple[dt.date, int, int]]] = {}
    for d, ix, count, lvl in days:
        by_week.setdefault(ix, []).append((d, count, lvl))

    weeks: list[dict] = []
    total_from_days = 0
    active_weeks = 0
    for ix in sorted(by_week):
        entries = sorted(by_week[ix], key=lambda x: x[0])
        wk_start = entries[0][0]
        wk_count = sum(c for _, c, _ in entries)
        wk_max_lvl = max(l for _, _, l in entries)
        # Blend week count and peak day level cleanly
        if wk_count == 0 and wk_max_lvl == 0:
            wk_level = 0
        elif wk_count >= 12 or wk_max_lvl >= 4:
            wk_level = 4
        elif wk_count >= 6 or wk_max_lvl >= 3:
            wk_level = 3
        elif wk_count >= 2 or wk_max_lvl >= 2:
            wk_level = 2
        else:
            wk_level = 1

        if wk_count > 0 or wk_max_lvl > 0:
            active_weeks += 1
        total_from_days += wk_count
        weeks.append({
            "week_start": wk_start.isoformat(),
            "label": MONTHS[wk_start.month],
            "count": wk_count,
            "level": wk_level,
        })

    h2 = re.search(r'id="js-contribution-activity-description"[^>]*>(.*?)</h2>', html, re.S)
    total = total_from_days
    if h2:
        mh = re.search(r"(\d[\d,]*)\s+contribution", re.sub(r"<[^>]+>", "", h2.group(1)))
        if mh:
            total = int(mh.group(1).replace(",", ""))

    recent_commits = sum(w["count"] for w in weeks[-8:])
    if recent_commits >= 40 or total >= 300:
        stage = 4
    elif recent_commits >= 15 or total >= 120:
        stage = 3
    elif recent_commits >= 4 or total >= 30:
        stage = 2
    else:
        stage = 1

    return {
        "username": USERNAME,
        "total_contributions": total,
        "active_weeks": active_weeks,
        "activity_stage": stage,
        "updated_at": dt.date.today().isoformat(),
        "weeks": weeks,
    }


def write_json_atomic(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def update_contributions() -> bool:
    target = DATA_DIR / "contributions.json"
    url = f"https://github.com/users/{USERNAME}/contributions"
    try:
        html = fetch_text(url)
        data = parse_contributions_html(html)
        write_json_atomic(target, data)
        print(f"Updated contributions: {data['total_contributions']} total, {data['active_weeks']} active weeks, stage {data['activity_stage']}/4")
        return True
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        print(f"Contributions fetch skipped (keeping last good file): {exc}")
        return False


def update_roadmap() -> bool:
    target = DATA_DIR / "roadmap.json"
    url = f"https://api.github.com/repos/{REPO}/issues?state=open&labels=roadmap&per_page=30"
    headers = {"Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    try:
        raw = fetch_text(url, headers=headers)
        issues = json.loads(raw)
        if not isinstance(issues, list):
            raise ValueError("Expected list from issues API")

        # Keep only real issues (exclude pull requests)
        real_issues = [it for it in issues if "pull_request" not in it]
        if not real_issues:
            print("Roadmap: 0 open issues labelled 'roadmap'; keeping existing roadmap.json")
            return False

        def sort_key(it: dict) -> tuple[int, str]:
            thumbs = int(it.get("reactions", {}).get("+1", 0))
            return (-thumbs, str(it.get("created_at", "")))

        real_issues.sort(key=sort_key)
        items = []
        for it in real_issues[:6]:
            title = str(it.get("title", "")).strip()
            title = re.sub(r"^\[roadmap\]\s*", "", title, flags=re.I)
            labels = [str(lb.get("name", "")) for lb in it.get("labels", []) if str(lb.get("name", "")).lower() != "roadmap"]
            category = labels[0].title() if labels else "Idea"
            votes = int(it.get("reactions", {}).get("+1", 0))
            items.append({
                "title": title[:64],
                "category": category[:16],
                "votes": votes,
                "status": "Open",
                "url": str(it.get("html_url", "")),
            })

        payload = {
            "source": "issues",
            "updated_at": dt.date.today().isoformat(),
            "items": items,
        }
        write_json_atomic(target, payload)
        print(f"Updated roadmap from {len(items)} open issue(s)")
        return True
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"Roadmap fetch skipped (keeping last good file): {exc}")
        return False


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    update_contributions()
    update_roadmap()


if __name__ == "__main__":
    main()
