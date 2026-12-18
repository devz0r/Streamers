"""Seed the wire log with observed 2026 Weeks 8-15. No retrospective forecasts."""
import json
import subprocess
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from streamer.config import get_config
from streamer.league.model import LeagueSnapshot
from streamer.roster.waiver_log import observe

ET = ZoneInfo("America/New_York")
REV = "57e8300b"


def revisions(profile, week):
    wed = datetime(2026, 9, 9, tzinfo=ET) + timedelta(weeks=week - 1)
    tue, cutoff, morning, end = (wed + timedelta(hours=h) for h in (-24, 2, 4, 17))
    path = f"data/leagues/{profile}/week_{week}.json"
    changes = subprocess.check_output(["git", "log", "--first-parent", "--format=%H %ct", REV, "--", path])
    pre, post = {}, {}
    for line in changes.decode().splitlines():
        sha, ts = line.split()
        built = datetime.fromtimestamp(int(ts), ET)
        if not tue <= built < end:
            continue
        raw = json.loads(subprocess.check_output(["git", "show", f"{sha}:{path}"]))
        synced = datetime.fromisoformat(raw["synced_at"]).astimezone(ET)
        if raw["season"] != 2026 or raw["week"] != week or synced > built:
            continue
        if tue <= synced <= built < cutoff:
            pre[synced] = sha, raw
        if morning <= synced < end:
            post[synced] = sha, raw
    return pre[max(pre)], post[min(post)]


def archived(profile, week):
    for _, data in revisions(profile, week):
        yield LeagueSnapshot.from_dict(data)


if __name__ == "__main__":
    for league in ("espn", "yahoo"):
        cfg = get_config(league)
        for w in range(8, 16):
            print(league, w, [observe(cfg, s)[0] for s in archived(league, w)])
