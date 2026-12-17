"""Descriptive ownership check using the archived public league snapshots.

Print aggregates only. A player missing from a later free-agent list need
not have been acquired. Only an actual roster assignment counts as held.
"""
import io
import json
import math
import subprocess
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from streamer.league.model import LONG_TERM_OUT_STATUSES
from streamer.roster.title_moves import pickup_fit

ROOT = "32e74653404a4570c09c4fdae28087b7df3ca475"
ET = ZoneInfo("America/New_York")


def git(*args):
    return subprocess.check_output(["git", *args])


def snapshots(profile, week):
    """Last Tuesday to early Wednesday ET build, then first Wednesday daytime build."""
    day = datetime(2026, 9, 9, tzinfo=ET) + timedelta(weeks=week - 1)
    path = f"data/leagues/{profile}/week_{week}.json"
    changes = git("log", "--first-parent", "--format=%H %ct", ROOT, "--", path).decode().splitlines()
    pre, post = [], []
    for line in changes:
        rev, ts = line.split()
        built = datetime.fromtimestamp(int(ts), ET)
        if not day - timedelta(days=1) <= built < day + timedelta(hours=17):
            continue
        data = json.loads(git("show", f"{rev}:{path}"))
        synced = datetime.fromisoformat(data["synced_at"]).astimezone(ET)
        if data["season"] != 2026 or data["week"] != week or synced > built:
            continue
        if day - timedelta(days=1) <= synced <= built < day + timedelta(hours=2):
            pre.append((synced, rev, data))
        if day + timedelta(hours=4) <= synced < day + timedelta(hours=17):
            post.append((synced, rev, data))
    return max(pre, default=None, key=lambda r: r[0]), min(post, default=None, key=lambda r: r[0])


def status(snapshot, pid):
    for team in snapshot["teams"]:
        if any(str(p["player_id"]) == pid for p in team["roster"]):
            return "ours" if team["is_mine"] else "rival"
    if any(str(p["player_id"]) == pid for p in snapshot["free_agents"]):
        return "listed"
    return "missing"


def observe(profile):
    fit = pickup_fit(profile)
    windows = {w: snapshots(profile, w) for w in range(8, 16)}
    records = []
    for w in range(8, 15):
        pre, post = windows[w]
        later = windows[w + 1][0]
        if not (pre and post and later):
            raise ValueError(f"Incomplete snapshots in {profile} week {w}")
        at, rev, a = pre
        raw = git("show", f"{rev}:results/{profile}/value_history.parquet")
        scores = pd.read_parquet(io.BytesIO(raw), columns=["season", "week", "player_id", "ros_value"])
        values = {str(p.player_id): p.ros_value for p in scores.itertuples()
                  if p.season == 2026 and p.week == w and pd.notna(p.ros_value)}
        pool = [p for p in a["free_agents"] if p.get("on_waivers") and p.get("team")
                and p["position"] in ("QB", "RB", "WR", "TE") and p["status"] not in LONG_TERM_OUT_STATUSES]
        if not pool:
            raise ValueError(f"No waiver evidence in {profile} week {w}")
        ranked = sorted((pid for pid in (str(p["player_id"]) for p in pool) if pid in values),
                        key=lambda pid: (-values[pid], pid))
        for p in pool:
            pid = str(p["player_id"])
            z = fit["intercept"] + fit["slope"] * float(p.get("percent_owned") or 0.) / 100
            records.append(dict(week=w, pre=at.strftime("%a %H:%M"), post=post[0].strftime("%H:%M"),
                                top=pid in ranked[:5], valued=pid in values, predicted=1 / (1 + math.exp(-z)),
                                morning=status(post[2], pid), next_window=status(later[2], pid)))
    return pd.DataFrame(records)


def format_counts(series):
    counts = Counter(series)
    return " / ".join(str(counts[k]) for k in ["rival", "ours", "listed", "missing"])


if __name__ == "__main__":
    for name in ("espn", "yahoo"):
        frame = observe(name)
        print(f"\n**{name.upper()}**\n")
        print("Week | Before ET | Wednesday ET | Valued / N | Wednesday check | Next window | Expected rival holdings")
        print("---|" * 6 + "---")
        for label, rows in [*frame.groupby("week"), ("All", frame), ("Top five", frame.loc[frame.top])]:
            single = rows.week.nunique() == 1
            print(label, rows.pre.iloc[0] if single else "—", rows.post.iloc[0] if single else "—",
                  f"{rows.valued.sum()} / {len(rows)}", format_counts(rows.morning),
                  format_counts(rows.next_window), f"{rows.predicted.sum():.1f}", sep=" | ")
