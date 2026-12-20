"""Paired snake drafts. Only one seat's draft limits vary within each comparison."""

import math
import re
from datetime import datetime

import numpy as np

from ..league.model import PlayerRow
from . import championship_replay as cr
from . import league_replay as lr

POLICIES = {"base": (), "one_qb": ("QB",), "one_te": ("TE",), "one_each": ("QB", "TE")}


def dated_board(rows, profile, season, kickoff):
    """Require one complete pre-draft snapshot with offset-aware timestamps."""
    players = {}
    dates = set()
    for row in rows:
        stamp, draft = (datetime.fromisoformat(row[k]) for k in ("as_of", "draft_at"))
        if (
            not stamp.tzinfo
            or not draft.tzinfo
            or not stamp < draft < kickoff
            or draft.year != season
        ):
            raise ValueError("Require as_of before draft and draft before NFL opener")
        dates.add(draft)
        pid, pos = row["player_id"].strip(), row["position"]
        value = float(row["value"])
        if (
            not re.fullmatch(r"00-\d{7}", pid)
            or pid in players
            or pos not in lr.NEEDS
            or row["profile"] != profile
            or int(row["season"]) != season
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError("Invalid board entry")
        players[pid] = PlayerRow(pid, pid, pos, ros_value=value)
    if len(dates) != 1:
        raise ValueError("Missing or conflicting draft dates")
    return [players[k] for k in sorted(players)]


def room(players, profile, seed, mine, policy):
    fmt = lr.FORMATS[profile]
    bench = 7 if profile == "espn" else 5
    limits = dict(lr.CAPS)
    for pos in POLICIES[policy]:
        limits[pos] = 1
    if not 0 <= mine < fmt.n_teams or len(set(p.player_id for p in players)) != len(players):
        raise ValueError("Invalid seat or duplicate player")
    ids = lr.draft(
        players,
        fmt.n_teams,
        np.random.default_rng(seed),
        bench=bench,
        slots=fmt.slot_counts,
        seat_caps={mine: limits},
    )
    size = sum(fmt.slot_counts.values()) + bench
    if any(len(roster) != size for roster in ids):
        raise ValueError("Incomplete draft")
    state = cr.from_draft(players, fmt, seed, mine, ids)
    cr.check(state, size)
    return state


def start_drafted_units(sides, available, opening_units):
    """Replace Week 1 streaming choices with the team's two draft picks."""
    units = {p.player_id: p for p in available}
    picks = [pid for pair in opening_units for pid in pair]
    if len(set(picks)) != len(picks) or len(opening_units) != len(sides):
        raise ValueError("Invalid opening unit rosters")
    for team, starters in sides.items():
        pair = [units[pid] for pid in opening_units[team]]
        for rows in (pair, starters[-2:]):
            if tuple(p.position for p in rows) != tuple(lr.UNIT_SLOTS):
                raise ValueError("Expected two unit slots")
        starters[-2:] = pair


def season_result(state, data, mine, waivers, opening_units=None):
    size = len(state.teams[0].roster)
    for w in range(1, lr.LAST_WEEK + 1):
        snap, pairs, active = cr.board(state, data.rows[w], w, data.year, data.cfg, data.bye)
        snap.bench_size = size - sum(snap.starting_slots.values())
        if w == lr.REG_WEEKS + 1:
            state.seeds = cr.playoff_state(snap, data.cfg).seeds
            state.stats.update(made=int(mine in active), bye=int(mine in state.seeds[:2]))
        if waivers and w > 1:
            pool = {p.player_id: p for p in snap.free_agents}
            cr.coverage(snap, [i for i in state.order if i in active], pool)
            cr.clear(state, active, pool, snap.starting_slots, mine, None)
        cr.check(state, size)
        sides = cr.starters(snap, pairs, active, data.units[w], mine, False, 0, state.stats)
        if w == 1 and opening_units is not None:
            start_drafted_units(sides, data.units[w], opening_units)
        cr.settle(state, w, pairs, sides, data.points, mine)
    t = state.teams[mine]
    if len(state.results) != 5 or t.wins + t.ties + t.losses != 14:
        raise ValueError("Unfinished replay")
    return dict(
        wins=t.wins + t.ties / 2,
        points=t.points_for,
        adds=t.acquisitions,
        **{k: state.stats[k] for k in ("made", "bye", "final", "title")},
    )


def summarize(df):
    """Count both directions of paired title flips, including unchanged rooms."""
    import pandas as pd

    keys = ["source", "profile", "season", "seed", "seat", "waivers"]
    if df.duplicated(keys + ["policy"]).any() or set(df.policy) != set(POLICIES):
        raise ValueError("Duplicate or unknown policy")
    base = df[df.policy == "base"][keys + ["title", "wins", "points", "made"]]
    if len(df) != len(base) * len(POLICIES):
        raise ValueError("Missing comparison")
    pairs = df.merge(base, on=keys, suffixes=("", "_base"), validate="m:1")
    if len(pairs) != len(df):
        raise ValueError("Missing baseline")
    pairs["gain"] = pairs.title > pairs.title_base
    pairs["loss"] = pairs.title < pairs.title_base
    for key in ["wins", "points", "made"]:
        pairs["delta_" + key] = pairs[key] - pairs[key + "_base"]
    if (
        (~pairs.changed)
        & (
            pairs.gain
            | pairs.loss
            | pairs.delta_wins.ne(0)
            | pairs.delta_points.ne(0)
            | pairs.delta_made.ne(0)
        )
    ).any():
        raise ValueError("Unchanged boards diverged")
    all_rows = pd.concat([pairs, pairs.assign(season="overall")], ignore_index=True)
    return all_rows.groupby(
        ["source", "profile", "season", "waivers", "policy"], as_index=False
    ).agg(
        n=("seat", "size"),
        changed=("changed", "sum"),
        wins=("wins", "mean"),
        points=("points", "mean"),
        playoffs=("made", "sum"),
        byes=("bye", "sum"),
        finals=("final", "sum"),
        titles=("title", "sum"),
        gains=("gain", "sum"),
        losses=("loss", "sum"),
        delta_wins=("delta_wins", "mean"),
        delta_points=("delta_points", "mean"),
        delta_playoffs=("delta_made", "sum"),
        adds=("adds", "mean"),
    )
