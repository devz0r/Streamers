"""Walk forward on public, pre-waiver snapshots. Write only anonymous decisions."""
import argparse
import io
import json
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow
from streamer.roster import competition as comp
from streamer.roster.title_moves import PICKUPS_BY_PHASE, TitleEngine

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


def ownership(data):
    owners = {str(p["player_id"]): None for p in data["free_agents"]}
    for team in data["teams"]:
        for p in team["roster"]:
            key = str(p["player_id"])
            if owners.get(key) is not None:
                raise ValueError("Ambiguous roster assignment")
            owners[key] = str(team["team_id"])
    return owners


def field(frame, name):
    return {str(pid): float(v) for pid, v in frame[name].dropna().items()}


def load(profile, pre):
    at, rev, data = pre
    week = data["week"]

    def read(name, key, columns):
        path = f"results/{profile}/{name}.parquet"
        raw = git("show", rev + ":" + path)
        rows = pd.read_parquet(io.BytesIO(raw), columns=["week", "season", key, *columns])
        return rows.loc[(rows.season == 2026) & (rows.week == week)].set_index(key)

    forecasts = field(read("skill_log", "player_id", ["blended_projection"]), "blended_projection")
    values = field(read("value_history", "player_id", ["ros_value"]), "ros_value")
    playoff = field(read("odds_log", "team_id", ["p_playoffs"]), "p_playoffs")

    def player(p):
        pid = str(p["player_id"])
        return PlayerRow(player_id=pid, name="", position=p["position"], team=p.get("team"),
                         status=p.get("status", ""), slot=p.get("slot", ""), on_waivers=p.get("on_waivers"),
                         percent_owned=p.get("percent_owned"), ros_value=values.get(pid),
                         projection=forecasts.get(pid))

    teams = [TeamRow(team_id=str(t["team_id"]), name="", is_mine=t["is_mine"],
                     waiver_rank=t["waiver_rank"], roster=[player(p) for p in t["roster"]])
             for t in data["teams"]]
    snap = LeagueSnapshot(profile=profile, platform=profile, league_id="", league_name="", season=2026,
                          week=week, slots=data["slots"], bench_size=data["bench_size"], teams=teams,
                          free_agents=[player(p) for p in data["free_agents"]], matchup=None, synced_at=at.isoformat())
    if sum(t.is_mine for t in teams) != 1:
        raise ValueError("Missing reference team")
    recs = set()
    # Only the last pre-waiver build's own move recommendations, where recorded.
    if week >= 14:
        rec = read("rec_log", "add_id", ["logged_at", "mine", "kind"])
        rec = rec.loc[rec.mine & (pd.to_datetime(rec.logged_at, utc=True) >= at)]
        recs = set(rec.index[(rec.kind == "move") & rec.logged_at.eq(rec.logged_at.max())].astype(str))
    return snap, playoff, recs


def incumbent(snapshot, playoffs):
    """Reconstruct today's formula using archived playoff odds for the phase means."""
    n = len(snapshot.teams)
    rank = np.array([t.waiver_rank for t in snapshot.teams])
    p = np.array([playoffs[t.team_id] for t in snapshot.teams])
    rates = {phase: (p * yes + (1 - p) * no)[:, None] for phase, (yes, no) in PICKUPS_BY_PHASE.items()}
    phase = "early" if snapshot.week <= 11 else "late" if snapshot.week <= 14 else "playoffs"
    # The common normalization of the phase rates cancels in the ratio.
    state = SimpleNamespace(snapshot=snapshot, n_teams=n, mine=snapshot.teams.index(snapshot.my_team),
                            rank=snapshot.my_team.waiver_rank, ranks=rank, model=SimpleNamespace(lag=0),
                            _live=rates, _rate_scale=lambda _: rates[phase].T)
    return {x.player_id: TitleEngine.claim_odds(state, x) for x in snapshot.free_agents if x.on_waivers}


def observed(profile):
    cases = {w: snapshots(profile, w) for w in range(8, 16)}
    last, previous = {}, {}
    history = {"Wednesday": [], "Next": []}
    rows = []
    if any(not (pre and post) for pre, post in cases.values()):
        raise ValueError("Missing pre- or post-processing archive")
    for w, (pre, post) in cases.items():
        snap, playoff, recs = load(profile, pre)
        current = {t.team_id: {p.player_id for p in t.roster} for t in snap.teams}
        if last and last.keys() != current.keys():
            raise ValueError("Roster identity mismatch")
        activity = {k: len(v - last[k]) for k, v in current.items()} if last else {}
        window = comp.features(snap, activity, previous)
        base = incumbent(snap, playoff)
        pool = {p.player_id: p for p in snap.free_agents}
        previous = {p.player_id: float(p.percent_owned) for p in snap.all_players() if p.percent_owned is not None}
        last = current
        outcomes = {"Wednesday": post[2]}
        if w < 15:
            outcomes["Next"] = cases[w + 1][0][2]
        for horizon, data in outcomes.items():
            if {str(t["team_id"]) for t in data["teams"]} != set(current):
                raise ValueError("Outcome identity mismatch")
            owners = ownership(data)
            y = window.labels(owners)
            actual = comp.targets(window, y)
            estimates = {}
            if w >= 10:
                estimates = {k: comp.predict(window, k, comp.fit(history[horizon], w, k)) for k in comp.COLUMNS}
            for i, pid in enumerate(window.pids):
                record = dict(week=w, horizon=horizon, observed=y[i] >= 0, missing=pid not in owners,
                              recommended=pid in recs, top=window.top[i], no_forecast=pool[pid].projection is None,
                              Current=base[pid][0], Current_ahead=base[pid][1],
                              any=actual[i, 0] if y[i] >= 0 else None, ahead=actual[i, 1] if y[i] >= 0 else None)
                for key, preds in estimates.items():
                    record[key], record[key + "_ahead"] = preds[i]
                rows.append(record)
            history[horizon].append((w, window, y))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=True, parents=True)
    for profile in ("espn", "yahoo"):
        observed(profile).to_csv(args.directory / f"archive-{profile}.csv", index=False)
