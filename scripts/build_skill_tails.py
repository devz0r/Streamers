"""Reconstruct historical skill ranges and extract separately archived editor samples."""
from __future__ import annotations

import argparse
import base64
from collections import defaultdict
import json
from pathlib import Path
import pickle
import re
import subprocess

import numpy as np
import pandas as pd

import audit_weekly_projections as weekly
from score_weekly_projections import panel
from streamer.config import get_config
from streamer.roster import deadlines, lineup, skill_tails
from streamer.roster.players import normalize_name
from streamer.teams import normalize_team

ARCHIVE = "35952b681816d0acf4f61a2ca658a2718f5e3040"
ROOT = Path(__file__).resolve().parents[1]
EDITOR = re.compile(r'<details class="card" id="ed-(espn|yahoo)">.*?'
                    r'<script type="application/json" class="ed-data">(.*?)</script>', re.S)


def replay(folder, data):
    parts = []
    for profile, group in data[data.year < 2026].groupby("profile"):
        projected = pickle.loads((folder / f"{profile}-weekly.pkl").read_bytes())
        tails = []
        for (year, week), batch in group.groupby(["year", "week"]):
            lookup = {p.player_id: p for p in projected[year, week]}
            for row in batch.itertuples():
                p = lookup[row.player]
                values = skill_tails.distribution(p)
                if (not values or p.projection != row.forecast or p.position != row.position
                        or not np.isfinite(p.projection_sd)):
                    raise ValueError("Replay does not match weekly panel")
                tails.append(dict(index=row.Index, **values))
        parts.append(panel(group).join(pd.DataFrame(tails).set_index("index"), validate="1:1"))
    return pd.concat(parts)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode()


def snapshots(commits, kicks):
    """Choose the latest page per team before looking at any roster or value."""
    chosen = defaultdict(list)
    for team, kickoff in kicks.items():
        eligible = [(t, sha) for t, sha in commits if t < kickoff]
        if eligible:
            chosen[max(eligible)].append(team)
    return chosen


def extract(html, teams, *, paired=False):
    seen = set()
    for profile, payload in EDITOR.findall(html):
        if profile in seen:
            raise ValueError("Duplicate editor")
        seen.add(profile)
        doc = json.loads(payload)
        if len(doc["players"]) != doc["m"] or doc["n"] != 5000:
            raise ValueError("Unexpected editor dimensions")
        samples = np.frombuffer(base64.b64decode(doc["s"], validate=True), dtype="<i2")
        samples = samples.reshape(doc["n"], doc["m"]) / 10
        for i, p in enumerate(doc["players"]):
            team = normalize_team(p["tm"])
            if team not in teams or p["pos"] not in weekly.POSITIONS or p["l"] or p["f"]:
                continue
            if p["p"] < (12 if p["pos"] == "QB" else 5):
                continue
            draws = samples[:, i]
            low, high = np.quantile(draws, [.15, .85])
            yield dict(profile=profile, name=normalize_name(p["n"]), position=p["pos"],
                       **({"draws": draws, "team_key": team} if paired else {}),
                       team=team, forecast=p["p"], floor15=low, ceiling85=high,
                       boom=(draws >= lineup.BIG_WEEK).mean(), bust=(draws <= 5).mean())
    if seen != {"espn", "yahoo"}:
        raise ValueError("Missing editor")


def archived(output, *, paired=False):
    cfg = get_config("espn")
    calendar, _ = deadlines.calendar(cfg, 2026)
    games = weekly.calendar(cfg.raw_dir, 2026)
    rows, manifest = [], []
    for week in range(3, 15):
        path = f"docs/week_{week}.html"
        revisions = git("log", "--format=%H %ct", ARCHIVE, "--", path)
        commits = [(pd.Timestamp(int(t), unit="s", tz="UTC"), sha)
                   for sha, t in map(str.split, revisions.splitlines())]
        kicks = {team: g[0] for (w, team), g in calendar.items() if w == week and g}
        if set(kicks) != set(games[games.week == week].team):
            raise ValueError("Missing kickoff")
        chosen = snapshots(commits, kicks)
        for (stamp, sha), teams in chosen.items():
            html = git("show", f"{sha}:{path}")
            editor = 'class="ed-data"' in html
            result = list(extract(html, teams, paired=paired)) if editor else []
            rows.extend(dict(week=week, year=2026, late=week >= 13, **r) for r in result)
            manifest.append(dict(week=week, commit=sha, saved_et=stamp.tz_convert("America/New_York"),
                                 teams=" ".join(sorted(teams)), editor=editor, eligible=len(result)))
        print("Week", week, "snapshots", len(chosen), "teams without page",
              len(kicks) - sum(map(len, chosen.values())))
    pd.DataFrame(manifest).to_csv(output / "tail_archive.csv", index=False)
    # Match identities only, never replace an archived forecast from another log.
    roster = pd.read_parquet(cfg.raw_dir / "rosters_weekly_2026.parquet",
                             columns=["team", "week", "position", "full_name", "gsis_id"])
    roster["team"] = roster.team.map(normalize_team)
    roster["name"] = roster.full_name.map(normalize_name)
    key = ["team", "week", "position", "name"]
    roster = roster.rename(columns={"gsis_id": "player"})[key + ["player"]].drop_duplicates()
    roster = roster[~roster.duplicated(key, keep=False)]
    data = pd.DataFrame(rows).merge(roster, on=key, how="left", validate="m:1")
    parts = []
    for profile, batch in data.groupby("profile"):
        obs = weekly.observations(get_config(profile), 2026, games)
        print(profile, "unmatched", batch.player.isna().sum(), "excluded", (batch.player == weekly.EXCLUDED).sum())
        batch = batch[batch.player != weekly.EXCLUDED]
        if batch.dropna(subset=["player"]).duplicated(["week", "player"]).any():
            raise ValueError("Multiple forecasts per player")
        batch = batch.merge(obs[weekly.KEY + ["score", "source", "offense_snaps"]],
                            on=weekly.KEY, how="left", validate="m:1")
        parts.append(batch.drop(columns=["name", "team", "player"]).fillna({"source": "unknown"}))
    return pd.concat(parts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("weekly_panel", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    raw = pd.read_parquet(args.weekly_panel)
    history = replay(args.folder, raw)
    published = pd.read_csv(ROOT / "reports/weekly_audit.csv.gz")
    pd.testing.assert_frame_equal(history[published.columns].reset_index(drop=True),
                                  published[published.year < 2026].reset_index(drop=True),
                                  check_dtype=False)
    both = pd.concat([history, archived(args.output)], ignore_index=True)
    both.round(8).to_csv(args.output / "skill_tails.csv.gz", index=False,
                         compression={"method": "gzip", "mtime": 0})
