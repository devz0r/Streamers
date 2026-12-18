"""Prospective waiver evidence. Keep sync observations independent of advice.

Public fields only. A team slot is the ordinal in sorted platform team IDs
within one season and league. Never persist the IDs, bids or request payloads.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import UTC, datetime

import pandas as pd

WIRE = "waiver_wire.parquet"
ODDS = "waiver_forecasts.parquet"
EVENTS = "waiver_events.parquet"
KEY = ["season", "league", "synced_at", "player_id"]


def read(cfg, file):
    path = cfg.results_dir / file
    return pd.read_parquet(path) if path.exists() else pd.DataFrame()


def _append(cfg, file, rows, keys):
    if not rows:
        return 0
    path = cfg.results_dir / file
    path.parent.mkdir(parents=True, exist_ok=True)
    old = read(cfg, file)
    new = pd.DataFrame(rows)
    if not old.empty:
        new = pd.concat([old, new], ignore_index=True)
    new = new.drop_duplicates(keys, keep="first")
    if len(new) > len(old):
        temp = path.with_suffix(".tmp")
        new.to_parquet(temp, index=False, compression="zstd")
        temp.replace(path)
    return len(new) - len(old)


def _context(snap):
    teams = sorted(snap.teams, key=lambda t: str(t.team_id))
    ids = [str(t.team_id) for t in teams]
    if len(ids) != len(set(ids)) or sum(t.is_mine for t in teams) != 1:
        raise ValueError("ambiguous team mapping")
    sig = json.dumps([snap.platform, snap.league_id, ids, str(snap.my_team.team_id)])
    ranks = [t.waiver_rank for t in teams]
    order = snap.rules.get("waiver") == "priority" and set(ranks) == set(range(1, len(ids) + 1))
    base = dict(season=snap.season, week=snap.week, synced_at=pd.Timestamp(snap.synced_at).tz_convert("UTC"),
                league=hashlib.sha256(sig.encode()).hexdigest()[:16], rank=snap.my_team.waiver_rank,
                priorities=json.dumps(ranks) if order else None)
    return base, teams


def observe(cfg, snap):
    """One ownership observation per player at sync, even on game days."""
    base, teams = _context(snap)
    rows = {}
    for i, t in enumerate(teams):
        for p in t.roster:
            pid = str(p.player_id)
            state = "ambiguous" if pid in rows else "ours" if t.is_mine else "rival"
            rows[pid] = dict(**base, player_id=pid, state=state, slot=i)
    for p in snap.free_agents:
        pid = str(p.player_id)
        state = {None: "unknown", True: "waiver", False: "free"}[p.on_waivers]
        if pid in rows and rows[pid]["state"] != state:
            state = "ambiguous"
        rows[pid] = dict(**base, player_id=pid, state=state, slot=None)
    feed = getattr(snap, "_executed_adds", None)
    for row in rows.values():
        row["feed_read"] = feed is not None
    observed = _append(cfg, WIRE, list(rows.values()), KEY)
    events = []
    slots = {str(t.team_id): i for i, t in enumerate(teams)}
    for pid, tid, ms, kind in feed or []:
        if tid not in slots:
            continue
        at = pd.Timestamp(ms, unit="ms", tz="UTC")
        if at > base["synced_at"] or at.year < snap.season:
            continue
        events.append(dict(season=snap.season, league=base["league"], player_id=pid, processed_at=at,
                           slot=slots[tid], ours=teams[slots[tid]].is_mine, kind=kind))
    added = _append(cfg, EVENTS, events, ["season", "league", "player_id", "processed_at", "kind", "slot"])
    return observed, added


def forecast(cfg, snap, report, engine, now=None):
    """Freeze the first live forecast per sync. Rebuilds cannot overwrite it."""
    base, _ = _context(snap)
    at = pd.Timestamp(now or datetime.now(UTC)).tz_convert("UTC")
    if not pd.Timedelta(0) <= at - base["synced_at"] < pd.Timedelta(hours=1):
        return 0
    previous = read(cfg, ODDS)
    if not previous.empty and ((previous.league == base["league"]) &
                               (previous.synced_at == base["synced_at"])).any():
        return 0
    priced = getattr(engine, "_check", None) or engine
    offers = defaultdict(list)
    odds = {}
    for kind, moves in (("single", report.title_moves or []), ("plan", report.plans or [])):
        for i, move in enumerate(moves, 1):
            pairs = move.moves if kind == "plan" else [(move.add, move.drop)]
            if kind == "plan":
                odds.update(move.claim_odds)
            for j, (add, drop) in enumerate(pairs, 1):
                options = move.drop_options or []
                if kind == "plan":
                    options = (move.drop_options or {}).get(drop.player_id, [])
                offers[add.player_id].append(dict(kind=kind, number=i, step=j, verdict=move.verdict,
                                                  drop=str(drop.player_id) if drop else None,
                                                  choices=[str(q.player_id) for q, _ in options]))
    rows = []
    for p in snap.free_agents:
        if p.on_waivers is not True and p.player_id not in offers:
            continue
        actions = offers.get(p.player_id, [])
        any_rival, ahead = odds.get(p.player_id) or priced.claim_odds(p)
        rows.append(dict(**base, player_id=str(p.player_id), logged_at=at, position=p.position,
                         percent_owned=p.percent_owned, p_rival=float(any_rival),
                         p_ahead=float(ahead) if base["priorities"] else None,
                         advised=any(x["verdict"] in ("claim", "plan") for x in actions),
                         offers=json.dumps(actions, separators=(",", ":"))))
    return _append(cfg, ODDS, rows, KEY)


def windows(wire, forecasts, events, *, forecast_only=False):
    """Pair a pre-clear forecast with observed holdings and separate events.

    Last Tuesday through Wednesday before 2 am ET, first Wednesday 4 am
    through before 5 pm ET, last pre-clear sync the following week.
    One forecast batch per cycle. Missing players and windows stay unknown.
    For calibration, select the last timely forecast batch even if a later
    sync did not finish pricing before cutoff. Never mix batches.
    """
    if wire.empty:
        return pd.DataFrame()
    et = "America/New_York"
    out = []
    for (year, league), pool in wire.groupby(["season", "league"]):
        local = pool.synced_at.dt.tz_convert(et)
        pre = pool[(local.dt.weekday == 1) | ((local.dt.weekday == 2) & (local.dt.hour < 2))]
        post = pool[(local.dt.weekday == 2) & local.dt.hour.between(4, 16)]

        for week, cycle in pre.groupby("week"):
            # Never let a repeated week number after the season's end
            # move a closed cohort's decision time into a different week.
            first = cycle.synced_at.min().tz_convert(et)
            tue = first.normalize() - pd.Timedelta(days=first.weekday() - 1)
            cutoff = tue + pd.Timedelta(hours=26)
            closes = cutoff + pd.DateOffset(weeks=1)
            cycle = cycle[cycle.synced_at < cutoff]
            eligible = forecasts
            if not forecasts.empty:
                eligible = forecasts[(forecasts.league == league) & (forecasts.season == year)
                                     & (forecasts.week == week) & forecasts.synced_at.isin(cycle.synced_at)
                                     & (forecasts.logged_at >= forecasts.synced_at)
                                     & (forecasts.logged_at < forecasts.synced_at + pd.Timedelta(hours=1))
                                     & (forecasts.logged_at < cutoff)]
            if forecast_only and eligible.empty:
                continue
            start = eligible.synced_at.max() if forecast_only else cycle.synced_at.max()
            batch = cycle[(cycle.synced_at == start) & (cycle.state == "waiver")].copy()
            if batch.empty:
                continue
            cols = ["advised", "p_rival", "p_ahead", "logged_at"]
            if forecasts.empty:
                for col in cols:
                    batch[col] = None
                since = start
            else:
                batch = batch.merge(eligible[KEY + cols], on=KEY, how="left", validate="1:1")
                since = batch.logged_at.max() if batch.logged_at.notna().any() else start
            morning = post[(post.week == week) & (post.synced_at > cutoff)
                           & (post.synced_at < tue + pd.Timedelta(days=2))].synced_at.min()
            following = pre[(pre.week == week + 1) & (pre.synced_at >= tue + pd.DateOffset(weeks=1))
                            & (pre.synced_at < closes)].synced_at.max()
            for horizon, end in (("morning", morning), ("next", following)):
                seen = pool[pool.synced_at == end].set_index("player_id")
                pickups = {}
                if not events.empty and pd.notna(end):
                    matches = events[(events.season == year) & (events.league == league)
                                     & (events.processed_at > since) & (events.processed_at <= end)]
                    for pid, group in matches.groupby("player_id"):
                        pickups[pid] = set(zip(group.kind, group.ours, group.slot))
                for f in batch.itertuples():
                    pid = f.player_id
                    state = "pending" if pd.isna(end) else "missing"
                    ahead = None
                    if pid in seen.index:
                        state = seen.at[pid, "state"]
                        if state == "rival" and pd.notna(f.priorities):
                            ahead = json.loads(f.priorities)[int(seen.at[pid, "slot"])] < f.rank
                    recorded = pickups.get(pid, set())
                    # Only positive evidence. No matching record cannot rule
                    # out an attempt, a losing claim or an incomplete feed.
                    adds = {(kind, ours) for kind, ours, slot in recorded}
                    won_ahead = None
                    if pd.notna(f.priorities) and ("WAIVER", False) in adds:
                        order = json.loads(f.priorities)
                        won_ahead = any(order[slot] < f.rank for kind, ours, slot in recorded
                                        if kind == "WAIVER" and not ours)
                    out.append(dict(season=year, week=week, horizon=horizon, player_id=pid, advised=f.advised,
                                    league=league, synced_at=start, logged_at=f.logged_at, rank=f.rank,
                                    closes_at=closes if horizon == "next" else None,
                                    observed_at=end, state=state, ahead=ahead, p_rival=f.p_rival, p_ahead=f.p_ahead,
                                    winner_ahead=won_ahead,
                                    rival_waiver=True if ("WAIVER", False) in adds else None,
                                    rival_free=True if ("FREEAGENT", False) in adds else None,
                                    own_waiver=True if ("WAIVER", True) in adds else None))
    return pd.DataFrame(out)
