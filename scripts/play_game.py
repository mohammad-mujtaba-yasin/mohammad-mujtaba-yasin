"""Process a CHAI / CODE / SHIP move submitted via GitHub Issue.

Security rules:
- Reads all untrusted issue text from environment variables only.
- Never passes issue text to a shell or eval.
- Validates move strictly against {"CHAI", "CODE", "SHIP"}.
- Uses built-in GITHUB_TOKEN with Python urllib REST API to comment & close.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
GAME_FILE = DATA_DIR / "game.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_assets  # noqa: E402

VALID_MOVES = ("CHAI", "CODE", "SHIP")
BEATS = {
    "CHAI": "CODE",
    "CODE": "SHIP",
    "SHIP": "CHAI",
}
FLAVOR = {
    ("CHAI", "CODE"): "Fresh chai fuels cleaner code.",
    ("CODE", "SHIP"): "Solid code ships with confidence.",
    ("SHIP", "CHAI"): "Shipping fast beats cold chai.",
}


def sanitize_username(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9-]", "", name.strip())
    return clean[:39] or "visitor"


def extract_move(title: str, body: str) -> str | None:
    # Prefer structured form answer from issue template dropdown
    m_form = re.search(r"###\s*Your move\s*\n+\s*(CHAI|CODE|SHIP)\b", body, re.I)
    if m_form:
        return m_form.group(1).upper()

    # Fallback: strict token match in title like "Play: CHAI" or "CHAI"
    m_title = re.search(r"\b(CHAI|CODE|SHIP)\b", title, re.I)
    if m_title:
        return m_title.group(1).upper()
    return None


def gh_request(method: str, url: str, token: str, payload: dict) -> None:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "mohammad-mujtaba-yasin-game-bot",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()


def post_and_close(repo: str, issue_number: int, token: str, comment: str) -> None:
    base = f"https://api.github.com/repos/{repo}/issues/{issue_number}"
    gh_request("POST", f"{base}/comments", token, {"body": comment})
    gh_request("PATCH", base, token, {"state": "closed"})


def process_move(author_raw: str, title: str, body: str, issue_number: int, dry_run: bool = False) -> tuple[bool, str]:
    author = sanitize_username(author_raw)
    move = extract_move(title, body)
    if move not in VALID_MOVES:
        msg = (
            f"Thanks for dropping by, @{author}. I could not read a valid move from this issue.\n\n"
            "Please open a new issue using the **Play CHAI / CODE / SHIP** template and pick exactly one of: "
            "`CHAI`, `CODE`, or `SHIP`. Closing this issue cleanly."
        )
        return False, msg

    game = json.loads(GAME_FILE.read_text(encoding="utf-8"))
    if issue_number and int(game.get("last_issue", 0)) == issue_number:
        return False, f"Issue #{issue_number} was already processed."

    prev_move = str(game.get("current_move", "CHAI")).upper()
    if prev_move not in VALID_MOVES:
        prev_move = "CHAI"
    prev_player = sanitize_username(str(game.get("last_player", "desk-default")))

    tallies = game.setdefault("tallies", {"CHAI": 0, "CODE": 0, "SHIP": 0, "DRAW": 0})
    rounds = int(game.get("rounds", 0)) + 1

    if move == prev_move:
        outcome = f"Draw! Both played {move}"
        tallies["DRAW"] = int(tallies.get("DRAW", 0)) + 1
        detail = "Same desk energy — tie round."
    elif BEATS[move] == prev_move:
        outcome = f"@{author} wins ({move} > {prev_move})"
        tallies[move] = int(tallies.get(move, 0)) + 1
        detail = FLAVOR[(move, prev_move)]
    else:
        outcome = f"@{prev_player} holds ({prev_move} > {move})"
        tallies[prev_move] = int(tallies.get(prev_move, 0)) + 1
        detail = FLAVOR[(prev_move, move)]

    history = list(game.get("history", []))
    history.insert(0, {
        "round": rounds,
        "issue": issue_number,
        "challenger": author,
        "move": move,
        "vs": prev_move,
        "outcome": outcome,
    })

    game.update({
        "rounds": rounds,
        "current_move": move,
        "last_player": author,
        "last_challenger": author,
        "last_challenger_move": move,
        "last_outcome": outcome,
        "last_issue": issue_number,
        "tallies": tallies,
        "history": history[:10],
    })

    if not dry_run:
        tmp = GAME_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(game, indent=2) + "\n", encoding="utf-8")
        tmp.replace(GAME_FILE)
        generate_assets.render_game(game)

    comment = (
        f"### Round #{rounds} — **{outcome}**\n\n"
        f"- Your move: **{move}** (`@{author}`)\n"
        f"- Previous move: **{prev_move}** (`@{prev_player}`)\n"
        f"- {detail}\n\n"
        f"The board is updated on the profile README. Next challenger must beat **{move}**."
    )
    return True, comment


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and resolve a CHAI/CODE/SHIP move issue.")
    parser.add_argument("--dry-run", action="store_true", help="Compute result without writing files or calling GitHub API.")
    args = parser.parse_args()

    author = os.environ.get("ISSUE_AUTHOR", "visitor")
    title = os.environ.get("ISSUE_TITLE", "")
    body = os.environ.get("ISSUE_BODY", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    issue_number_raw = os.environ.get("ISSUE_NUMBER", "0").strip()
    issue_number = int(issue_number_raw) if issue_number_raw.isdigit() else 0

    updated, comment = process_move(author, title, body, issue_number, dry_run=args.dry_run)
    print(f"updated={updated}")
    print(comment)

    if not args.dry_run and repo and issue_number and token:
        post_and_close(repo, issue_number, token, comment)


if __name__ == "__main__":
    main()
