"""Replay fixed lineup plans against verified weekly inactive listings."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
import logging
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from audit_weekly_projections import calendar, observations
from grade_championship import inputs, cr, lr, nflverse
from streamer.roster import deadlines, lineup


def flat(lu):
    return [p for ps in lu.values() for p in ps]


def possible(p):
    return 0 < p.play_probability < 1


def early(lu, roster):
    """Precommit the best certain, early same-position backup once."""
    used = {p.player_id for p in flat(lu)}
    out = {slot: list(ps) for slot, ps in lu.items()}
    for slot, ps in out.items():
        for i, starter in enumerate(ps):
            if not possible(starter):
                continue
            cutoff = lineup._kick(starter) - lineup.INACTIVES_LEAD
            pool = [p for p in roster if p.player_id not in used and p.position == starter.position
                    and p.play_probability == 1 and lineup._kick(p) <= cutoff]
            if pool:
                ps[i] = max(pool, key=lambda p: p.week_value)
                used.add(ps[i].player_id)
    return out


def execute(lu, pairs, inactive):
    """Recheck legal moves as news arrives, including simultaneous absences."""
    out = {slot: list(ps) for slot, ps in lu.items()}
    swaps = []
    for x, b in sorted(pairs, key=lambda pair: lineup._kick(pair[0])):
        if x.player_id not in inactive:
            continue
        if b.player_id in inactive and lineup._kick(b) <= lineup._kick(x):
            continue
        now = lineup._kick(x) - lineup.INACTIVES_LEAD
        if lineup._kick(b) <= now or b.player_id in {p.player_id for p in flat(out)}:
            continue
        slot = next(s for s, ps in out.items() if x in ps)
        move = lineup._reach(b, slot, x, out, lineup._kick(x))
        if move is None:
            continue
        if isinstance(move, tuple):
            y, flex = move
            if lineup._kick(y) <= now:
                continue
            out[flex][out[flex].index(y)] = b
            out[slot][out[slot].index(x)] = y
        else:
            out[slot][out[slot].index(x)] = b
        swaps.append(x.player_id)
    return flat(out), swaps


def plans(roster, slots, opp, seed):
    candidates = lineup.enumerate_lineups(roster, slots)
    full = [lu for lu in candidates if len(flat(lu)) == sum(slots.values())]
    base = max(full, key=lineup._projected)
    flex, moves = lineup.flex_last(base)
    covered = lineup.flex_last(lineup.best_expected(full, roster))[0]
    win = lineup.optimise(roster, slots, opp, n_sims=5000, seed=seed, opponent_mode="ideal").best_win.starters
    arms = dict(fixed=base, bench=base, flex=flex, early=early(flex, roster),
                covered=covered, win=win, win_fixed=win)
    if any(len(flat(lu)) != sum(slots.values()) for lu in arms.values()):
        raise ValueError("Short lineup")
    return {k: (v, [] if k in ("fixed", "win_fixed") else lineup.swap_pairs(v, roster))
            for k, v in arms.items()}, len(moves)


def total(players, scores):
    return round(sum(scores.get(p.player_id, np.nan) for p in players), 6)


def compare(options, moves, inactive, scores, stamps):
    row = dict(moves=moves)
    first = min(lineup._kick(p) for p in flat(options["fixed"][0]))
    for arm, (lu, pairs) in options.items():
        starters = flat(lu)
        final, swaps = execute(lu, pairs, inactive)
        row[arm] = total(final, scores)
        row[arm+"_ids"] = tuple(sorted(p.player_id for p in final))
        row[arm+"_swaps"] = tuple(sorted(swaps))
        row[arm+"_plans"] = len(pairs)
        row[arm+"_absent"] = sum(possible(p) and p.player_id in inactive for p in starters)
        row[arm+"_q"] = sum(map(possible, starters))
        row[arm+"_dated"] = all(stamps.get(p.player_id, pd.NaT) < first
                                for p in starters + [b for _, b in pairs] if possible(p))
    return row


def decision(roster, slots, opp, seed, inactive, scores, stamps, lead):
    # Strictly before kickoff, including an exact tie with the announcement.
    cutoff = timedelta(minutes=lead) - timedelta(microseconds=1)
    with patch.object(lineup, "INACTIVES_LEAD", cutoff):
        options, moves = plans(roster, slots, opp, seed)
        return compare(options, moves, inactive, scores, stamps)


def run(task):
    folder, profile, year = task
    logging.disable(logging.WARNING)
    data = inputs(folder, profile, year)
    cfg = data.cfg
    lineup.use_profile(cfg)
    fmt = lr.FORMATS[profile]
    obs = observations(cfg, year, calendar(cfg.raw_dir, year))
    obs = obs[obs.position.isin(["QB", "RB", "WR", "TE"])].dropna(subset=["player"])
    if obs.duplicated(["week", "player"]).any():
        raise ValueError("Ambiguous observations")
    reports = pd.read_parquet(cfg.raw_dir / f"injuries_{year}.parquet")
    clock = deadlines.calendar(cfg, year)[0]
    rows = []
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for offset in range(1701, 1709):
            seed = year*1000 + offset
            state = cr.initial(data.rows[1], fmt, seed, 0)
            for w in range(1, 15):
                snap, pairs, active = cr.board(state, data.rows[w], w, year, cfg, data.bye)
                if w > 1:
                    pool = {p.player_id: p for p in snap.free_agents}
                    cr.coverage(snap, state.order, pool)
                    cr.clear(state, active, pool, snap.starting_slots, 0, None)
                cr.check(state)
                sides = cr.starters(snap, pairs, active, data.units[w], 0, False, seed, state.stats)
                slots = dict(snap.starting_slots, DST=1, K=1)
                labels = obs[obs.week == w]
                scores = labels.set_index("player").score.to_dict()
                inactive = set(labels.loc[labels.source.eq("inactive"), "player"])
                injury = reports[reports.week.eq(w) & reports.report_status.isin(["Questionable", "Doubtful"])]
                stamps = (injury.groupby("gsis_id").date_modified.max().to_dict()
                          if "date_modified" in injury else {})
                scores.update({p.player_id: data.points[w, p.player_id] for p in data.units[w]})
                for i, j in pairs + [(b, a) for a, b in pairs]:
                    key = dict(profile=profile, year=year, draft=offset, week=w, seat=i)
                    if min(len(sides[i]), len(sides[j])) < sum(slots.values()):
                        rows.append(dict(**key, status="short"))
                        continue
                    roster = [p for p in snap.teams[i].roster if lr._plays(p)] + sides[i][-2:]
                    if not any(map(possible, roster)):
                        rows.append(dict(**key, status="no_risk"))
                        continue
                    for p in roster + sides[j]:
                        p.kickoff = clock[w, p.team][0].isoformat()
                    for lead in (90, 60):
                        row = decision(roster, slots, sides[j], seed*256+w*16+i, inactive, scores, stamps, lead)
                        rows.append(dict(**key, status="eligible", lead=lead, opponent=total(sides[j], scores), **row))
                cr.settle(state, w, pairs, sides, data.points, 0)
            print(profile, year, offset, len(rows), flush=True)
    return pd.DataFrame(rows)


def anonymous(data):
    for suffix in ("_ids", "_swaps"):
        cols = [c for c in data if c.endswith(suffix)]
        codes = {}
        for c in cols:
            def encode(values):
                if not isinstance(values, tuple):
                    return None
                if suffix == "_swaps":
                    return " ".join(str(codes.setdefault(x, len(codes))) for x in values)
                return codes.setdefault(values, len(codes))
            data[c] = data[c].map(encode)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    tasks = [(args.folder, p, y) for p in ("espn", "yahoo") for y in range(2022, 2026)]
    with ProcessPoolExecutor(4) as pool:
        data = pd.concat(list(pool.map(run, tasks)), ignore_index=True)
    anonymous(data).to_csv(args.out, index=False, compression={"method": "gzip", "mtime": 0})
