"""Reconstruct pre-decision skill projections from first-parent Git history."""

from __future__ import annotations

import argparse
import io
import subprocess
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from streamer.config import get_config
from streamer.scoring import STAT_COLUMNS, rescore
from streamer.teams import normalize_team

REV = "3ba0fb8597c1a0e846c3993351c35edb41908796"
YEAR = 2026
ET = "America/New_York"
TIMES = ("waiver", "midweek", "kickoff")
SOURCES = ("platform_projection", "vegas_points", "sleeper_projection", "model_projection")
FIELDS = ("season", "week", "nfl_id", "team", "position", "status", "logged_at",
          "blended_projection", "projection", "pre_platform_projection", "vegas_version", *SOURCES)
KEY = ["week", "nfl_id"]
GRID = np.array([g for g in product(range(6), repeat=len(SOURCES)) if sum(g) <= 5]) / 10
ROOT = Path(__file__).resolve().parents[1]


def schedule(frame):
    games = frame.loc[frame.season.eq(YEAR) & frame.game_type.eq("REG") & frame.week.between(3, 14)]
    if set(games.week) != set(range(3, 15)) or games.result.isna().any():
        raise ValueError("Expected completed Weeks 3–14")
    kick = pd.to_datetime(games.gameday + " " + games.gametime).dt.tz_localize(ET)
    out = []
    for row, when in zip(games.itertuples(), kick):
        # Wednesday through Monday games all belong to the same NFL week.
        wed = when.normalize() - pd.DateOffset(days=(when.weekday() - 2) % 7)
        for team in (row.home_team, row.away_team):
            out.append(dict(team=normalize_team(team), week=row.week, kickoff=when,
                            waiver=wed + pd.Timedelta(hours=3.5), midweek=wed + pd.Timedelta(hours=36)))
    df = pd.DataFrame(out)
    if df.duplicated(["week", "team"]).any() or df.groupby("week").waiver.nunique().max() != 1:
        raise ValueError("Ambiguous week or team")
    return df


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def commits(profile, rev):
    path = f"results/{profile}/skill_log.parquet"
    history = git("log", "--first-parent", "--reverse", "--format=%H %ct", rev, "--", path)
    changes = []
    for line in history.decode().splitlines():
        sha, stamp = line.split()
        changes.append((sha, pd.Timestamp(int(stamp), unit="s", tz="UTC")))
    if not changes or not pd.Series([t for _, t in changes]).is_monotonic_increasing:
        raise ValueError("Missing or unordered first-parent log history")

    def load(sha):
        data = io.BytesIO(git("show", f"{sha}:{path}"))
        file = pq.ParquetFile(data)
        return file.read(columns=[c for c in FIELDS if c in file.schema.names]).to_pandas().reindex(columns=FIELDS)

    return changes, load


def reconstruct(games, changes, load):
    """Never resurrect a projection retained from a previous refresh."""
    selected = []
    cache = {}
    for checkpoint in TIMES:
        for deadline, teams in games.loc[games[checkpoint].le(games.kickoff)].groupby(checkpoint):
            revision = next(((sha, t) for sha, t in reversed(changes) if t < deadline), None)
            if revision is None:
                continue
            sha, published = revision
            if sha not in cache:
                raw = load(sha)
                raw["logged_at"] = pd.to_datetime(raw.logged_at, utc=True, format="mixed", errors="coerce")
                fresh = raw.loc[raw.logged_at.eq(raw.logged_at.max())].copy()
                fresh["team"] = fresh.team.map(normalize_team)
                cache[sha] = fresh
            batch = cache[sha]
            valid = (batch.season.eq(YEAR) & batch.logged_at.lt(deadline) & batch.logged_at.le(published)
                     & batch.logged_at.ge(deadline - pd.Timedelta(hours=24)))
            at = batch.loc[valid].merge(teams[["team", "week", "kickoff"]], on=["team", "week"],
                                        validate="many_to_one")
            if len(at):
                selected.append(at.assign(checkpoint=checkpoint, deadline=deadline, sha=sha,
                                          committed=published))
    if not selected:
        raise ValueError("No eligible pregame snapshots")
    rows = pd.concat(selected, ignore_index=True)
    valid = rows.nfl_id.notna() & rows.blended_projection.notna()
    rows = rows.loc[valid]
    return rows.loc[~rows.duplicated(KEY + ["checkpoint"], keep=False)].copy()


def outcomes(stats, roster, snaps, games, scoring):
    """Verify complete feeds per scheduled team before assigning a zero."""
    stats = stats.loc[stats.season_type.eq("REG")].copy()
    stats["actual"] = rescore(stats, scoring, "fantasy_points_ppr", STAT_COLUMNS)
    roster = roster.loc[roster.game_type.eq("REG") & roster.gsis_id.notna()].copy()
    snaps = snaps.loc[snaps.game_type.eq("REG")].copy()
    for frame in [stats, roster, snaps]:
        frame["team"] = frame.team.map(normalize_team)
    team_keys = ["week", "team"]
    ids = team_keys + ["nfl_id"]
    stat = stats.rename(columns={"player_id": "nfl_id"})
    points = stat.groupby(ids, as_index=False).actual.sum(min_count=1)
    points["label"] = "stat"
    players = roster.rename(columns={"gsis_id": "nfl_id"}).drop_duplicates(ids, keep=False)
    live = snaps.loc[snaps.offense_snaps.gt(0) & snaps.pfr_player_id.notna()]
    live = live.rename(columns={"pfr_player_id": "pfr_id"})
    covered = games[team_keys].merge(stat[team_keys].drop_duplicates()).merge(live[team_keys].drop_duplicates())
    if len(covered) != len(games):
        raise ValueError("Incomplete team stat or snap feed")
    players = players.merge(covered, on=team_keys, validate="many_to_one")
    on_field = live[team_keys + ["pfr_id"]].drop_duplicates().assign(snapped=True)
    players = players.merge(on_field, how="left", on=team_keys + ["pfr_id"])
    # A stat on a different franchise or a missing point value is not a zero.
    players = players.merge(points[KEY].drop_duplicates().assign(found=True), how="left", on=KEY)
    zero = players.loc[players.found.isna()].copy()
    zero["label"] = np.where(zero.snapped.eq(True), "snap", "roster")
    zero["actual"] = 0.
    return pd.concat([points, zero[points.columns]], ignore_index=True)


def eligible(frame, profile):
    ok = (frame.position.isin(["QB", "RB", "WR", "TE"]) & frame.status.fillna("").eq("")
          & frame.blended_projection.ge(3))
    if profile == "yahoo":
        ok &= ~(frame.position.eq("QB") & frame.week.lt(9))
    return frame.loc[ok].copy()


def incumbent(frame, profile):
    """Replay the Yahoo final step only where it did not yet exist."""
    base = frame.blended_projection.copy()
    if profile != "yahoo":
        return base
    valid = frame.platform_projection.gt(.5) & frame.platform_projection.le(frame.position.map(MAX))
    for week in sorted(frame.week.unique()):
        apply = frame.week.eq(week) & frame.pre_platform_projection.isna() & valid
        if not apply.any():
            continue
        train = frame.loc[frame.week.lt(week) & frame.checkpoint.eq("kickoff") &
                          frame.label.eq("stat") & valid & frame.actual.notna()]
        if len(train) < 150:
            continue
        prior = train.pre_platform_projection.fillna(train.blended_projection)
        x = train.platform_projection - prior
        den = x @ x
        if den > 0:
            weight = np.clip((x @ (train.actual - prior)) / den * len(train) / (len(train) + 300), 0., 1.)
            base.loc[apply] += weight * (frame.loc[apply, "platform_projection"] - base.loc[apply])
    return base


MAX = {"QB": 50., "RB": 45., "WR": 45., "TE": 40.}


def sources(frame):
    src = frame[list(SOURCES)].copy()
    src.loc[~frame.vegas_version.eq(2), "vegas_points"] = np.nan
    return src.where(src.gt(.5) & src.le(frame.position.map(MAX), axis=0))


def mass(frame):
    return 1 / frame.groupby(KEY).week.transform("size").to_numpy()


def fit(train, prior):
    """Small convex blend. Missing source gaps are exactly zero in every arm."""
    if train.empty:
        return prior.copy()
    s = sources(train)
    x = s.sub(train.base, axis=0).fillna(0.).to_numpy()
    y = (train.actual - train.base).to_numpy()
    w = mass(train)
    gram = (x.T * w) @ x
    n = w @ s.notna().to_numpy()
    penalty = 300 * np.diag(gram) / np.maximum(1., n)
    # In a tie on a wholly absent source, preserve the prior when feasible.
    loss = ((GRID @ gram) * GRID).sum(axis=1) - 2 * (GRID @ (x.T @ (w * y)))
    loss += ((GRID - prior) ** 2) @ penalty
    tied = GRID[np.isclose(loss, loss.min(), atol=1e-10, rtol=0.)]
    return tied[np.argmin(((tied - prior) ** 2).sum(axis=1))].copy()


def blend(frame, weights):
    gaps = sources(frame).sub(frame.base, axis=0).fillna(0.)
    return frame.base + gaps.to_numpy() @ weights


def walk(frame, profile):
    """Walk forward one NFL week at a time, keeping every deadline in its week."""
    if frame.duplicated(KEY + ["checkpoint"]).any():
        raise ValueError("Duplicate projection at one decision time")
    data = frame.assign(base=incumbent(frame, profile))
    parts, weights = [], []
    for week in range(6, 15):
        train = data.loc[data.week.lt(week) & data.actual.notna()]
        common = fit(train, np.zeros(len(SOURCES)))
        weights.append((week, "pooled", *common))
        for checkpoint in TIMES:
            past = train.loc[train.checkpoint.eq(checkpoint)]
            test = data.loc[data.week.eq(week) & data.checkpoint.eq(checkpoint)]
            local = fit(past, common)
            weights.append((week, checkpoint, *local))
            parts.append(test.assign(pooled=blend(test, common), timed=blend(test, local)))
    return (pd.concat(parts, ignore_index=True),
            pd.DataFrame(weights, columns=["week", "checkpoint", *SOURCES]))


def grade(g, col):
    error = (g[col] - g.actual).to_numpy()
    w = mass(g)
    return np.array([np.sqrt(np.average(error ** 2, weights=w)), np.average(abs(error), weights=w)])


def evaluation(g, candidate, reference):
    delta = grade(g, candidate) - grade(g, reference)
    weeks = [grade(w, candidate)[0] - grade(w, reference)[0] for _, w in g.groupby("week")]
    better = sum(v < -1e-10 for v in weeks)
    worse = sum(v > 1e-10 for v in weeks)
    passed = delta[0] < 0 and delta[1] <= 0 and better >= 2 and worse <= 1
    return f"{delta[0]:+.5f}", f"{delta[1]:+.5f}", better, worse, "pass" if passed else "defer"


def table(headers, rows):
    print("|", " | ".join(headers), "|")
    print("|---|" + "---:|" * (len(headers) - 1))
    for row in rows:
        print("|", " | ".join(map(str, row)), "|")
    print()


def groups(frame):
    for checkpoint in TIMES:
        yield checkpoint, frame.loc[frame.checkpoint.eq(checkpoint)]
    yield "all", frame


def close_pairs(overlap):
    """Descriptive comparison only. Compare players locking at the same time."""
    index = [*KEY, "position", "lock", "actual"]
    wide = overlap.rename(columns={"kickoff": "lock"}).pivot(index=index, columns="checkpoint", values="base").dropna().reset_index()
    wide = wide.loc[wide.waiver.ge(6)]
    rows = []
    for (wk, _, _), block in wide.groupby(["week", "position", "lock"]):
        a, b = np.triu_indices(len(block), k=1)
        waiver = block.waiver.to_numpy()
        # Orient each pair with the original pick first. Skip exact ties.
        diff = waiver[a] - waiver[b]
        close = (abs(diff) > 1e-9) & (abs(diff) <= 2 + 1e-9)
        first = np.where(diff > 0, a, b)[close]
        other = np.where(diff > 0, b, a)[close]
        actual = block.actual.to_numpy()
        change = actual[other] - actual[first]
        for checkpoint in TIMES[1:]:
            later = block[checkpoint].to_numpy()
            switched = later[other] > later[first] + 1e-9
            gain = change[switched]
            rows.append(dict(week=wk, checkpoint=checkpoint, pairs=len(first), flips=len(gain),
                             better=(gain > 0).sum(), worse=(gain < 0).sum(), gain=gain.sum()))
    return pd.DataFrame(rows)


def score(data, weights):
    df = data.dropna(subset=["actual"])
    if any(set(g.week) != set(range(6, 15)) for _, g in groups(df)):
        raise ValueError("Incomplete evaluation period")
    table(["Time", "Player-weeks", "Records", "Snap", "Roster", "Age, min", "Platform",
           "Market", "Sleeper", "Internal"],
          [(time, len(g.drop_duplicates(KEY)), len(g), g.label.eq("snap").sum(), g.label.eq("roster").sum(),
            f"{(g.deadline - g.logged_at).dt.total_seconds().median() / 60:.0f}",
            *sources(g).count()) for time, g in groups(df)])
    table(["Time", "Week", "N", "Archived", "Incumbent", "Pooled", "Timed"],
          [(time, wk, len(w.drop_duplicates(KEY)),
            *("%.5f / %.5f" % tuple(grade(w, col)) for col in ("blended_projection", "base", "pooled", "timed")))
           for time, g in groups(df) for wk, w in [*g.groupby("week"), ("All", g)]])
    table(["Time", "Comparison", "Δ RMSE", "Δ MAE", "Better", "Worse", "Gate"],
          [(time, f"{model} vs {ref}", *evaluation(g, model, ref))
           for time, g in groups(df) for model, ref in
           [("pooled", "base"), ("timed", "base"), ("timed", "pooled")]])
    table(["Week", "Pooled", *TIMES],
          [(wk, *(" / ".join(str(round(v * 100)) for v in g.set_index("checkpoint").loc[k, list(SOURCES)])
                  for k in ("pooled", *TIMES))) for wk, g in weights.groupby("week")])
    overlap = df.loc[df.groupby(KEY).checkpoint.transform("size").eq(3)]
    table(["Same players", "N", "Incumbent", "Pooled", "Timed"],
          [(time, len(g), *("%.5f / %.5f" % tuple(grade(g, k)) for k in ("base", "pooled", "timed")))
           for time, g in groups(overlap) if time != "all"])

    pairs = close_pairs(overlap)
    table(["Time", "Close pairs", "Flips", "Better", "Worse", "Ties", "Points per flip", "Weeks +", "Weeks −"],
          [(key, int(t.pairs), int(t.flips), int(t.better), int(t.worse),
            int(t.flips - t.better - t.worse), f"{t.gain / t.flips:+.3f}" if t.flips else "N/A",
            by_week.gt(0).sum(), by_week.lt(0).sum())
           for key, g in pairs.groupby("checkpoint", sort=False)
           for t in [g.sum(numeric_only=True)] for by_week in [g.groupby("week").gain.sum()]])
    table(["Matched week", "N", "Waiver", "Midweek", "Kickoff"],
          [(wk, len(w) // 3, *(f"{grade(w.loc[w.checkpoint.eq(t)], 'base')[0]:.5f}" for t in TIMES))
           for wk, w in overlap.groupby("week")])


def run(profile, rev=REV):
    cfg = get_config(profile)

    def read(name):
        return pd.read_parquet(cfg.raw_dir / f"{name}_{YEAR}.parquet")

    games = schedule(pd.read_parquet(cfg.raw_dir / "schedules.parquet"))
    changes, load = commits(profile, rev)
    archived = reconstruct(games, changes, load)
    labels = outcomes(read("player_stats"), read("rosters_weekly"), read("snap_counts"),
                      games, cfg._profile.get("offense_scoring"))
    f = eligible(archived, profile).merge(labels, on=KEY + ["team"], how="left", validate="many_to_one")
    data, weights = walk(f, profile)
    print(f"{len(changes)} revisions, {archived.sha.nunique()} snapshots, {len(archived)} records, "
          f"{len(f)} eligible, {len(f) - len(data)} warm-up, {data.actual.isna().sum()} unresolved in test.\n")
    score(data, weights)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=["espn", "yahoo"])
    args = parser.parse_args()
    run(args.profile)
