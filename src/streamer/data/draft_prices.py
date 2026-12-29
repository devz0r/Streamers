"""Keep one dated copy a day of draft rankings and average draft position.

    python -m streamer.data.draft_prices

Past draft prices cannot be fetched later, so each day from July 1 until the
season's first kickoff is saved for two uses: testing whether experts beat the
draft price late in drafts, and pricing the draft itself. FantasyPros' API is
the only source. ESPN's and Yahoo's terms of use bar automated collection, so
their own pages are not read here (DECISIONS.md, "Daily draft prices").

The copies are FantasyPros' data: they stay on the runner with the rest of it
(``data/raw/fantasypros/draft/``, restored between runs, ignored by git) and are
never displayed. Prints dates and counts only, because the log is public.
"""

from __future__ import annotations

import gzip
import json
import logging
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

from ..config import Config, get_config
from ..roster.locked import EASTERN
from . import fantasypros as fp

log = logging.getLogger(__name__)

KINDS = ("DRAFT", "ADP")
#: A real list is far longer; a short one means the request was not understood.
MIN_PLAYERS = 100
#: The key allows 100 calls a day, shared with the page, and one a second.
TRIES_A_DAY, PAUSE = 3, 1.1
#: Their licence does not cover player pictures or past statistics.
NOT_LICENSED = re.compile(r"image|photo|headshot|stats|points", re.I)


def first_kickoff(cfg: Config, year: int) -> date:
    """The season's first game, or a safe late date before the schedule is out."""
    from .nflverse import load_schedules

    try:
        games = load_schedules(cfg)
        days = games.loc[(games["season"] == year) & (games["week"] == 1), "gameday"].dropna()
        if len(days):
            return date.fromisoformat(str(days.min())[:10])
    except Exception as exc:  # noqa: BLE001 - the prices matter more than the exact last day
        log.warning("Schedule unavailable (%s); saving until September 10", type(exc).__name__)
    return date(year, 9, 10)


def in_window(cfg: Config, today: date) -> bool:
    return today >= date(today.year, 7, 1) and today.month <= 9 and today < first_kickoff(cfg, today.year)


def path_for(cfg: Config, day: date) -> Path:
    return fp.cache_dir(cfg) / "draft" / str(day.year) / f"{day.isoformat()}.json.gz"


def fetch(cfg: Config, year: int, kind: str) -> list[dict]:
    """Every listed player's row. One call for all positions, or one each if that is refused."""
    path = f"/{year}/consensus-rankings"
    params = {"type": kind, "scoring": fp.conf(cfg).get("scoring", "PPR")}

    def rows(position: str) -> list[dict]:
        time.sleep(PAUSE)
        found = fp._players(fp._get(path, {**params, "position": position}, cfg, hours=0))
        return [{k: v for k, v in r.items() if not NOT_LICENSED.search(k)} for r in found]

    everyone = rows("ALL")
    if len(everyone) >= MIN_PLAYERS:
        return everyone
    # Ranks may then be within the position, so say which one was asked for.
    return [{**r, "asked_position": p} for p in fp.POSITIONS for r in rows(p)]


def save(cfg: Config, now: datetime) -> tuple[int, str]:
    """Save today's lists once. Returns an exit code and a line safe for the log."""
    today = now.astimezone(EASTERN).date()
    if not in_window(cfg, today):
        return 0, "Draft prices: outside July 1 to kickoff, nothing to save"
    target = path_for(cfg, today)
    held = json.loads(gzip.decompress(target.read_bytes())) if target.exists() else {"lists": {}, "tries": 0}
    missing = [k for k in KINDS if k not in held["lists"]]
    if not missing:
        return 0, f"Draft prices: {today} already saved"
    if not fp.api_key():
        return 1, "Draft prices: FANTASYPROS_API_KEY is not set"
    if held["tries"] >= TRIES_A_DAY:
        return 1, f"Draft prices {today}: still MISSING {', '.join(missing)} after {TRIES_A_DAY} tries"
    held["tries"] += 1
    for kind in missing:
        rows = fetch(cfg, today.year, kind)
        if len(rows) >= MIN_PLAYERS:
            held["lists"][kind] = {"saved_at": now.isoformat(), "players": rows}
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(".part")
    part.write_bytes(gzip.compress(json.dumps(held).encode()))
    part.replace(target)
    sizes = ", ".join(f"{k} {len(v['players'])}" for k, v in held["lists"].items()) or "nothing"
    absent = [k for k in KINDS if k not in held["lists"]]
    days = len(list(target.parent.glob("*.json.gz")))
    line = f"Draft prices {today}: holding {sizes}; {days} daily files"
    return (1, f"{line}; MISSING {', '.join(absent)}") if absent else (0, line)


def main() -> int:
    from .odds import _load_dotenv

    cfg = get_config()
    _load_dotenv(cfg.root)
    code, line = save(cfg, datetime.now(EASTERN))
    print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
