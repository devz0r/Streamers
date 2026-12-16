"""Build the public veteran history from nflverse, one row per signing.

Weekly roster status is an observation, not an exact transaction timestamp.
Only earlier weeks supply context. Games and promotions are outcomes. Run
python scripts/build_signing_history.py [first_season] [last_season].
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from streamer.teams import normalize_team

SKILL = ("QB", "RB", "WR", "TE")
ON = ("ACT", "RES", "INA", "DEV")
MIN_GAP = 3
RAW = Path("data/raw")


def _load(name, season=None):
    path = RAW / (f"{name}_{season}.parquet" if season else f"{name}.parquet")
    if path.exists():
        return pd.read_parquet(path)
    import nflreadpy

    loader = getattr(nflreadpy, f"load_{name}")
    return (loader(seasons=[season]) if season else loader()).to_pandas()


def _regular(frame):
    d = frame[frame.get("game_type", frame.get("season_type")) == "REG"].copy()
    d["team"] = d.team.map(normalize_team)
    return d


def contract(deals, gid, team, season, start, end):
    """A year alone cannot distinguish a camp deal from an in-season deal."""
    unknown = dict(apy_pct=None, value=None, minimum=None)
    if not {"gsis_id", "team", "year_signed", "date_signed"} <= set(deals):
        return unknown
    hit = deals[(deals.gsis_id == gid) & (deals.team.map(normalize_team) == team)
                & (deals.year_signed == season)]
    dates = pd.to_datetime(hit.date_signed, errors="coerce")
    hit = hit[(dates > start) & (dates <= end)]
    if len(hit) != 1:
        return unknown
    row = hit.iloc[0]
    pct = row.get("apy_cap_pct")
    return dict(apy_pct=pct, value=row.get("value"), minimum=None if pd.isna(pct) else pct < 0.0065)


def compact(values):
    return json.dumps(values, separators=(",", ":"), allow_nan=False)


def outcomes(weeks, completed, games, complete):
    """Games are distinct (week, franchise, PPR) triples, including later clubs."""
    observed = [w for w, done in zip(weeks, completed, strict=True) if done]
    debut = games[0][0] if games else None
    points = sum(g[2] for g in games)
    return dict(team_weeks=compact(weeks), completed=compact(completed), qualifying=compact(games),
                team_games_left=len(weeks), debut_week=debut, games=len(games),
                played=True if games else False if complete else None,
                debut_wait=sum(w < debut for w in observed) if debut else None,
                ppg=round(points / len(games), 4) if games else None,
                ptg=round(points / len(observed), 4) if observed else None)


def appearances(rosters, stats, snaps, finished):
    """Require both feeds for each finished game before imputing any zero."""
    keys = ["season", "week", "team"]
    for label, feed in (("stats", stats), ("snaps", snaps)):
        missing = finished - set(feed[keys].itertuples(index=False, name=None))
        if missing:
            raise ValueError(f"missing {label}: {sorted(missing)[:10]}")
    ids = rosters.dropna(subset=["pfr_id", "gsis_id"])[["pfr_id", "gsis_id"]].drop_duplicates()
    ids = ids[~ids.pfr_id.duplicated(keep=False)]
    snaps["gsis_id"] = snaps.pfr_player_id.map(ids.set_index("pfr_id").gsis_id)
    on = snaps[snaps.offense_snaps > 0]
    print("unmapped offensive skill snap rows by season",
          on[on.position.isin(SKILL) & on.gsis_id.isna()].season.value_counts().to_dict())
    key = keys + ["gsis_id"]
    pts = stats.rename(columns={"player_id": "gsis_id"})[key + ["fantasy_points_ppr"]].drop_duplicates()
    if pts.duplicated(key).any() or pts.fantasy_points_ppr.isna().any():
        raise ValueError("conflicting or missing PPR")
    field = on.dropna(subset=["gsis_id"])[key + ["offense_pct"]].drop_duplicates(key)
    d = pts.merge(field, on=key, how="outer")
    d = d[d[keys].apply(tuple, axis=1).isin(finished)].copy()
    print("snap-only zeroes by season", d[d.fantasy_points_ppr.isna()].season.value_counts().to_dict())
    d["points"] = d.fantasy_points_ppr.fillna(0.0).round(5)
    return d.sort_values(["season", "week", "team"])


def scheduled_count(year):
    # Buffalo at Cincinnati in week 17 of 2022 was later cancelled.
    return 256 if year < 2021 else 271 if year == 2022 else 272


def build(first, last):
    seasons = range(first - 3, last + 1)
    sched = _load("schedules")
    sched = sched[sched.season.isin(seasons) & sched.game_type.eq("REG")].copy()
    sched["date"] = pd.to_datetime(sched.gameday)
    sched["done"] = sched.home_score.notna() & sched.away_score.notna()
    calendar = sorted(set(zip(sched.season, sched.week)))
    idx = {key: i for i, key in enumerate(calendar)}
    weeks = defaultdict(list)
    finished = set()
    for r in sched.sort_values("week").itertuples():
        for team in (normalize_team(r.home_team), normalize_team(r.away_team)):
            weeks[r.season, team].append(int(r.week))
            if r.done:
                finished.add((r.season, r.week, team))
    starts = sched.groupby(["season", "week"]).date.min()
    cutoff = sched[sched.done].date.max().date().isoformat()
    frames = defaultdict(list)
    for year in seasons:
        season = sched[sched.season == year]
        if len(season) != scheduled_count(year):
            raise ValueError(f"incomplete schedule {year}")
        if year < last and not season.done.all():
            raise ValueError(f"unfinished season {year}")
        for name in ("rosters_weekly", "snap_counts", "player_stats"):
            frames[name].append(_regular(_load(name, year)))
        roster = frames["rosters_weekly"][-1]
        missing = {(w, t) for y, w, t in finished if y == year} - set(zip(roster.week, roster.team))
        if missing:
            raise ValueError(f"missing rosters {year}: {sorted(missing)}")
        print(year, "completed", int(season.done.sum()), "roster weeks", roster.week.nunique(),
              "DEV teams", roster[roster.status == "DEV"].team.nunique(),
              "statuses", roster.status.value_counts().to_dict())
    rost, snaps, stats = (pd.concat(frames[k], ignore_index=True) for k in
                          ("rosters_weekly", "snap_counts", "player_stats"))
    games = appearances(rost, stats, snaps, finished)
    try:
        deals = _load("contracts")
    except Exception as exc:  # optional, never impute a contract
        print("contracts unavailable", type(exc).__name__)
        deals = pd.DataFrame()
    print("contract dates available", "date_signed" in deals)
    gmap = defaultdict(dict)
    for (gid, year), rows in games.groupby(["gsis_id", "season"]):
        gmap[gid][year] = rows
    rost = rost[rost.position.isin(SKILL) & rost.gsis_id.notna()].copy()
    rost["t"] = [idx[y, w] for y, w in zip(rost.season, rost.week)]
    rost = rost.sort_values(["t", "team", "status"])
    mates = {k: g for k, g in rost.groupby(["team", "position"])}
    shares = {k: g for k, g in snaps.groupby(["season", "team", "position"])}
    rows = []
    audit = Counter()
    statuses = defaultdict(Counter)
    for gid, history in rost.groupby("gsis_id"):
        on = history[history.status.isin(ON)]
        times = on.t.unique()
        for prev, now in zip(times, times[1:]):
            year, week = map(int, calendar[now])
            gap = int(now - prev - 1)
            if year < first or week < 2 or gap < MIN_GAP:
                continue
            past = gmap[gid]
            prior = max((y for y in past if y < year and len(past[y]) >= 4), default=None)
            if not prior:
                continue
            audit["eligible"] += 1
            earlier, landing = on[on.t == prev], on[on.t == now]
            left = history[history.t < now].iloc[-1]
            statuses[year][left.status] += 1
            if len(earlier) != 1 or len(landing) != 1:
                audit["ambiguous"] += 1
                continue
            here = landing.iloc[0]
            team, pos = here.team, here.position
            left_team = earlier.iloc[0].team
            if team == left_team:
                audit["same_team"] += 1
                continue
            if left.status.startswith(("SUS", "PUP", "EXE", "NWT")):
                audit[left.status[:3]] += 1
                continue
            # Use only weeks strictly before the signing, including for reserve moves.
            m = mates[team, pos]
            m = m[(m.gsis_id != gid) & (m.season == year) & (m.t < now)]
            active = set(m[m.t.between(now-6, now-4) & (m.status == "ACT")].gsis_id)
            reserve = set(m[m.t.between(now-3, now-1) & (m.status == "RES")].gsis_id)
            need = len(active & reserve) if week >= 7 else None
            previous = [w for w in weeks[year, team] if w < week][-2:]
            sn = shares.get((year, team, pos))
            lead = regulars = None
            if sn is not None and len(previous) == 2:
                sn = sn[sn.week.isin(previous) & (sn.gsis_id != gid)]
                if sn.week.nunique() == 2 and sn.gsis_id.notna().all():
                    share = sn.groupby("gsis_id").offense_pct.sum() / 2
                    lead, regulars = round(share.max(), 5), int((share >= .4).sum())
            rem = [w for w in weeks[year, team] if w >= week]
            done = [(year, w, team) in finished for w in rem]
            complete = bool(sched[sched.season == year].done.all())
            mine = past.get(year, games.iloc[:0])
            later = mine[mine.week >= week]
            played = [[int(r.week), r.team, float(r.points)] for r in later.itertuples()]
            labels = outcomes(rem, done, played, complete)
            before = max([y for y in past if y < year] + ([year] if (mine.week < week).any() else []))
            prior_ppg = round(float(past[prior].points.mean()), 5)
            promotion = on[(on.season == year) & (on.week > week) & (on.team == team) & (on.status == "ACT")]
            birth = pd.to_datetime(here.birth_date, errors="coerce")
            after = sum(w >= labels["debut_week"] and ok for w, ok in zip(rem, done)) if played else 0
            rows.append(dict(
                gsis_id=gid, name=here.full_name, position=pos, season=year, week=week, team=team,
                gap_weeks=gap, seasons_since_game=year-before,
                age=round((pd.Timestamp(year, 9, 1)-birth).days / 365.25, 1) if pd.notna(birth) else None,
                left_team=left_team, left_as=f"{left.status}/{left.status_description_abbr or ''}",
                landed_as=here.status, promotion_week=promotion.week.min() if here.status == "DEV" else None,
                **contract(deals, gid, team, year, starts[year, week-1], starts[year, week]),
                need=need, lead_share=lead, n_regulars=regulars, prior_season=prior, prior_ppg=prior_ppg,
                snap_pct=round(later.offense_pct.sum(min_count=1) / after, 4) if after else None,
                ratio=round(labels["ppg"]/prior_ppg, 4) if played and prior_ppg > 0 else None,
                # Planned opportunities at signing, before a future cancellation.
                planned=len(rem) + int(year == 2022 and team in ("BUF", "CIN") and week <= 17),
                cutoff=cutoff, complete=complete, **labels))
    for y in sorted(statuses):
        print(y, "latest status before gap return", dict(statuses[y]))
    print("sequential exclusions", dict(audit), "retained", len(rows))
    return pd.DataFrame(rows)


def verify(table):
    """Independent of raw files and network. Reject truncated or inconsistent exports."""
    if table.empty or table.duplicated(["gsis_id", "season", "week"]).any():
        raise ValueError("empty or duplicate signings")
    for r in table.itertuples():
        weeks, flags, games = map(json.loads, (r.team_weeks, r.completed, r.qualifying))
        if not (r.prior_season < r.season and r.week >= 2 and r.gap_weeks >= MIN_GAP
                and r.left_team != r.team and r.landed_as in ON and r.position in SKILL
                and not r.left_as.startswith(("SUS", "PUP", "EXE", "NWT"))
                and weeks == sorted(set(weeks)) and all(w >= r.week for w in weeks)
                and all(type(f) is bool for f in flags) and (not r.complete or all(flags))
                and games == sorted(games) and len({(w, t) for w, t, _ in games}) == len(games)
                and all(w >= r.week and normalize_team(t) and pd.notna(p) for w, t, p in games)
                and pd.isna(r.minimum) == pd.isna(r.apy_pct)
                and (pd.isna(r.minimum) or r.minimum == (r.apy_pct < .0065))):
            raise ValueError(f"invalid signing at row {r.Index}")
        labels = outcomes(weeks, flags, games, r.complete)
        labels["ratio"] = round(labels["ppg"]/r.prior_ppg, 4) if games and r.prior_ppg > 0 else None
        for key, value in labels.items():
            got = getattr(r, key)
            if value is None:
                valid = pd.isna(got)
            elif isinstance(value, str):
                valid = value == got
            else:
                valid = abs(float(got) - value) < .00011
            if not valid:
                raise ValueError(f"{key} at row {r.Index}")


if __name__ == "__main__":
    table = build(int(sys.argv[1]) if len(sys.argv) > 1 else 2016,
                  int(sys.argv[2]) if len(sys.argv) > 2 else 2026)
    verify(table)
    csv = table.to_csv(index=False)
    print("sha256", hashlib.sha256(csv.encode()).hexdigest())
    print("=== CSV ===")
    print(csv, end="")
    print("=== END ===")
