"""Replay one confirmed waiver pair per draft. Only use trusted weekly caches."""
from __future__ import annotations

import argparse
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from streamer.config import get_config
from streamer.league.model import breaks_limit
from streamer.roster import league_replay as lr, lineup, ros_backtest, sanity, waiver_wait
from streamer.roster.projections import load_history
from streamer.roster.title_moves import TitleEngine
from streamer.roster.waiver_plans import _keeps_minimums

WEEKS = (4, 8, 12, 14)


def legal(snap, add, drop):
    roster = snap.my_team.roster
    updated = [p for p in roster if p.player_id != drop.player_id] + [add]
    return (not sanity.move_problems(snap, add, drop) and not breaks_limit(roster, updated, lr.CAPS)
            and _keeps_minimums(updated, roster))


def choose(snap, cfg, seed, sims):
    snap.rules.update(waiver="priority", waiver_order="rolling", position_limits=lr.CAPS)
    for p in snap.free_agents:
        p.on_waivers = True
    engine = TitleEngine(snap, cfg, n_sims=sims, candidates=8, drops=2, seed=seed)
    for move in sorted(engine.moves(5), key=lambda m: -m.gain_now):
        if move.verdict == "claim" and not move.how and legal(snap, move.add, move.drop):
            check = engine.confirmation()
            stats = waiver_wait.price(check, move)
            return (move.add.player_id, move.drop.player_id), dict(
                **stats, objective=check.objective, prior_net=move.net,
                position=move.add.position, tagged_drop=bool(move.drop.status))
    return None, {}


def fill(roster, free, slots, reserved=None):
    for slot in lr._holes(roster, slots):
        pool = [p for p in free if p is not reserved and lr._plays(p) and p.position in lr.ELIGIBLE[slot]]
        for add in sorted(pool, key=lambda p: -p.week_value):
            drop = lr._droppable(roster, add, protect=lr.best_lineup(roster, slots))
            if drop:
                roster.remove(drop)
                roster.append(add)
                free.remove(add)
                break


def request(snap, pair, revisit):
    """Only the original pair may be revisited. No fallback after a lost claim."""
    if not pair:
        return None, "pass"
    x, y = pair
    add = next((p for p in snap.free_agents if p.player_id == x), None)
    drop = next((p for p in snap.my_team.roster if p.player_id == y), None)
    if not add:
        owner = next((t for t in snap.teams if any(p.player_id == x for p in t.roster)), None)
        return None, "missing" if owner is None else "filled" if owner.is_mine else "rival"
    if not drop or not legal(snap, add, drop):
        return None, "illegal"
    if revisit:
        players = [p for p in snap.my_team.roster if p.player_id != y] + [drop, add]
        levels = np.array([[p.projection if lr._plays(p) else 0. for p in players]])
        if not waiver_wait.improves([p.position for p in players], levels, snap.starting_slots)[0]:
            return None, "declined"
    return (add, drop), "submitted"


def clear(snap, order, manager, claim):
    """One rolling claim each. Successful teams go last, in processing order."""
    free = {p.player_id: p for p in snap.free_agents}
    unused, spent = [], []
    for j in order:
        roster = snap.teams[j].roster
        if j == manager:
            add, drop = claim or (None, None)
            won = bool(add and add.player_id in free)
        else:
            add = max((p for p in free.values() if not p.is_long_term_out), key=lr._value, default=None)
            drop = lr._droppable(roster, add, protect=lr.best_lineup(roster, snap.starting_slots)) if add else None
            won = bool(drop and lr._value(add) >= lr._value(drop) + lr.UPGRADE)
        if won:
            roster.remove(drop)
            roster.append(free.pop(add.player_id))
        (spent if won else unused).append(j)
    held = [[p.player_id for p in t.roster] for t in snap.teams]
    assert sum(map(len, held)) == len({x for ids in held for x in ids})
    return held, unused + spent, manager in spent


def cover(snap, order, team, review_pair=None):
    """Sensitivity: a valid review at our turn precedes lower-ranked hole fills.

    Leave the target in the pool for higher priority optional claims in clear().
    The default fills all holes before any discretionary request.
    """
    reserved = None
    for j in order:
        fill(snap.teams[j].roster, snap.free_agents, snap.starting_slots, reserved)
        if j == team and review_pair:
            claim, _reason = request(snap, review_pair, True)
            if claim:
                reserved = claim[0]


def run(weekly, points, byes, cfg, fmt, season, i, sims, priority_review=False):
    seed = 1000 * season + i
    team = i % fmt.n_teams
    week = WEEKS[i % len(WEEKS)]
    result = dict(season=season, seed=seed, week=week)
    pair = state = None

    def batch(snapshot):
        nonlocal pair, state
        snap = snapshot(team)
        order = sorted(range(fmt.n_teams), key=lambda j: snap.teams[j].waiver_rank)
        protect = priority_review and arm == "wait" and snap.week == week + 1
        cover(snap, order, team, pair if protect else None)
        if snap.week == week:
            check = (tuple(order), tuple(tuple(p.player_id for p in t.roster) for t in snap.teams))
            if state is None:
                state = check
                pair, stats = choose(snap, cfg, seed, sims)
                result.update(stats, eligible=bool(pair), rank=order.index(team) + 1)
            assert state == check
        active = snap.week in (week, week + 1)
        revisit = snap.week == week + 1
        submit = (arm == "now" and snap.week == week) or (arm == "wait" and revisit)
        claim, reason = request(snap, pair if submit else None, revisit)
        held, order, won = clear(snap, order, team if active else None, claim)
        if submit:
            result[arm + "_status"] = ("won" if won else "lost") if claim else reason
        if arm == "wait" and snap.week == week and pair:
            result["taken"] = any(pair[0] in ids for ids in held)
        return held, order

    for arm in ("now", "wait", "hold"):
        if arm != "now" and not pair:
            break
        replay = lr.play(season, seed, weekly, points, byes, cfg, fmt=fmt, checkpoints=(),
                         win_sims=50, waiver_round=batch, keep_sims=True)
        f = replay.finals
        result[arm + "_wins"] = f["wins"][team]
        result[arm + "_points"] = sum(replay.scores[w][team] for w in range(week, fmt.reg_weeks + 1))
        result[arm + "_playoffs"] = int(team in f["made"])
        result[arm + "_titles"] = int(team == f["champion"])
        g = next(g for g in replay.games if g["week"] == week and team in (g["a"], g["b"]))
        result[arm + "_week_win"] = g["won"] if team == g["a"] else 1 - g["won"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=lr.FORMATS)
    parser.add_argument("cache", type=Path)
    parser.add_argument("season", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--leagues", type=int, default=24)
    parser.add_argument("--sims", type=int, default=1200)
    parser.add_argument("--sensitivity", type=Path, help="Completed primary CSV for this season")
    args = parser.parse_args()
    cfg = get_config(args.profile)
    lineup.use_profile(cfg)
    weekly = pickle.loads(args.cache.read_bytes())
    year = args.season
    weeks = list(range(1, 18))
    rows = {w: weekly[year, w] for w in weeks}
    points = lr.points_by_week(load_history(cfg), year)
    byes = ros_backtest.byes(pd.read_parquet(cfg.raw_dir / "schedules.parquet"), year, weeks)
    results = []
    indices = range(101, 101 + args.leagues)
    if args.sensitivity:
        if args.sensitivity.resolve() == args.output.resolve():
            parser.error("Use a separate sensitivity output")
        earlier = pd.read_csv(args.sensitivity).set_index("seed")
        if list(earlier.index) != [1000 * year + i for i in indices]:
            parser.error("Incomplete primary batch")
        indices = [seed - 1000 * year for seed in earlier.index[earlier.defer.eq(True)]]
        if not indices:
            pd.DataFrame(columns=["season", "seed"]).to_csv(args.output, index=False)
    for i in indices:
        row = run(rows, points, byes, cfg, lr.FORMATS[args.profile], year, i, args.sims,
                  priority_review=bool(args.sensitivity))
        if args.sensitivity:
            primary = earlier.loc[row["seed"]]
            assert row["defer"] and abs(row["edge"] - primary.edge) < 1e-10
            for key in ("now_wins", "now_titles", "now_status", "hold_wins", "hold_titles", "taken"):
                assert row[key] == primary[key]
            row["original_status"] = primary.wait_status
            row["original_titles"] = primary.wait_titles
            row["original_wins"] = primary.wait_wins
        results.append(row)
        pd.DataFrame(results).to_csv(args.output, index=False)
        print(year, args.profile, i, flush=True)


if __name__ == "__main__":
    main()
