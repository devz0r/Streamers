"""Paired waiver queues. One intervention per draft, with rolling priority."""

import argparse
import pickle
from pathlib import Path

import pandas as pd

from streamer.config import get_config
from streamer.league.model import breaks_limit
from streamer.roster import claim_queue, league_replay as lr, lineup, ros_backtest, sanity
from streamer.roster.projections import load_history
from streamer.roster.title_moves import TitleEngine
from streamer.roster.waiver_plans import PlanFinder, _keeps_minimums

ARMS = ("incumbent", "single", "candidate", "chosen")
WEEKS = (3, 6, 9, 12)


def choose(snap, cfg, seed, sims):
    engine = TitleEngine(snap, cfg, n_sims=sims, candidates=8, drops=2, seed=seed)
    moves = engine.moves(5)
    plans = [p for p in PlanFinder(engine, moves).find(3) if p.verdict == "plan"]
    single = next((((m.add, m.drop),) for m in sorted(moves, key=lambda m: -m.gain_now)
                   if m.verdict == "claim" and not m.how and not m.watch
                   and not sanity.move_problems(snap, m.add, m.drop)), ())
    current = tuple(max(plans, key=lambda p: p.gain).moves) if plans else single
    decision = claim_queue.recommend(engine, moves, current)
    if decision is None:
        return {arm: current for arm in ARMS}, {"supported": False}
    prices = {arm: getattr(decision, arm) for arm in ARMS}
    stats = {"supported": True, "shared_edge": decision.shared_edge,
             "objective": engine.objective}
    for arm, price in prices.items():
        stats[arm + "_value"] = price.value
        stats[arm + "_any"] = sum(b.probability for b in price.branches if b.acquired)
    return {arm: p.queue for arm, p in prices.items()}, stats


def fill(roster, free, slots):
    """Before optional claims, cover missing starters as in the league replay."""
    for slot in lr._holes(roster, slots):
        for add in sorted((p for p in free if lr._plays(p) and p.position in lr.ELIGIBLE[slot]),
                          key=lambda p: -p.week_value):
            drop = lr._droppable(roster, add, protect=lr.best_lineup(roster, slots))
            if drop:
                roster.remove(drop)
                roster.append(add)
                free.remove(add)
                break


def clear(snap, order, manager, queue):
    """Process rolling waivers. Each rival seeks at most one upgrade.

    Rivals take the best remaining season value at their turn, using the
    same upgrade bar as league_replay. A miss keeps the manager's place.
    """
    free = {p.player_id: p for p in snap.free_agents}
    waiting, used = [], []
    earned = []
    requests = list(enumerate(queue))
    for t in order:
        roster = snap.teams[t].roster
        if t == manager:
            won = attempt(roster, free, requests, earned)
        else:
            available = [p for p in free.values() if not p.is_long_term_out]
            add = max(available, key=lr._value, default=None)
            drop = lr._droppable(roster, add, protect=lr.best_lineup(roster, snap.starting_slots)) if add else None
            won = bool(drop and lr._value(add) >= lr._value(drop) + lr.UPGRADE)
            if won:
                roster.remove(drop)
                roster.append(free.pop(add.player_id))
        (used if won else waiting).append(t)
    # Rivals' lists are exhausted. Each further win moves us to the back again.
    while requests and attempt(snap.teams[manager].roster, free, requests, earned):
        used.remove(manager)
        used.append(manager)
    return waiting + used, earned


def attempt(roster, free, requests, earned):
    while requests:
        i, (add, drop) = requests.pop(0)
        if add.player_id not in free or not any(p.player_id == drop.player_id for p in roster):
            continue
        updated = [p for p in roster if p.player_id != drop.player_id] + [free[add.player_id]]
        if breaks_limit(roster, updated, lr.CAPS) or not _keeps_minimums(updated, roster):
            continue
        roster[:] = updated
        free.pop(add.player_id)
        earned.append(i)
        return True
    return False


def run(weekly, points, byes, cfg, fmt, season, i, sims):
    seed = 1000 * season + i
    team = i % fmt.n_teams
    week = WEEKS[i % len(WEEKS)]
    result = dict(season=season, seed=seed, week=week)
    choices = {}
    prior = None
    cache = {}

    def batch(snapshot):
        nonlocal prior
        snap = snapshot(team)
        order = sorted(range(fmt.n_teams), key=lambda j: snap.teams[j].waiver_rank)
        for j in order:
            fill(snap.teams[j].roster, snap.free_agents, fmt.slot_counts)
        active = snap.week == week
        if active:
            snap.rules.update(waiver="priority", waiver_order="rolling", position_limits=lr.CAPS)
            for p in snap.free_agents:
                p.on_waivers = True
            state = (tuple(order), tuple(tuple(p.player_id for p in t.roster) for t in snap.teams))
            if not choices:
                prior = state
                queues, stats = choose(snap, cfg, seed, sims)
                choices.update(queues)
                result.update(stats)
                result["rank"] = order.index(team) + 1
            assert prior == state
        queue = choices[arm] if active else ()
        order, won = clear(snap, order, team if active else None, queue)
        if active:
            result[arm + "_landed"] = len(won)
            result[arm + "_fallback"] = int(any(any(queue[k][1].player_id == queue[j][1].player_id
                                                     for k in range(j)) for j in won))
            result[arm + "_miss"] = int(bool(queue) and 0 not in won)
        held = [[p.player_id for p in t.roster] for t in snap.teams]
        assert len(set(order)) == fmt.n_teams
        assert len({pid for ids in held for pid in ids}) == sum(map(len, held))
        return held, order

    for arm in ARMS:
        key = tuple((x.player_id, y.player_id) for x, y in choices.get(arm, ()))
        if key in cache:
            match = cache[key]
            for col in ("landed", "fallback", "miss", "wins", "points", "playoffs", "titles"):
                result[arm + "_" + col] = result[match + "_" + col]
        else:
            replay = lr.play(season, seed, weekly, points, byes, cfg, fmt=fmt, checkpoints=(),
                             win_sims=50, waiver_round=batch)
            key = tuple((x.player_id, y.player_id) for x, y in choices[arm])
            cache[key] = arm
            result[arm + "_wins"] = replay.finals["wins"][team]
            result[arm + "_points"] = sum(g["score_a"] if g["a"] == team else g["score_b"]
                                          for g in replay.games if team in (g["a"], g["b"]))
            result[arm + "_playoffs"] = int(team in replay.finals["made"])
            result[arm + "_titles"] = int(team == replay.finals["champion"])
        result[arm + "_requests"] = len(key)
        result[arm + "_changed"] = int(choices[arm] != choices["incumbent"])
        result[arm + "_backups"] = len(key) - len({drop for _, drop in key})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=lr.FORMATS)
    parser.add_argument("cache", type=Path)
    parser.add_argument("season", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--leagues", type=int, default=16)
    parser.add_argument("--sims", type=int, default=1200)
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
    for i in range(1, args.leagues + 1):
        results.append(run(rows, points, byes, cfg, lr.FORMATS[args.profile], year, i, args.sims))
        pd.DataFrame(results).to_csv(args.output, index=False)
        print(year, args.profile, i, flush=True)


if __name__ == "__main__":
    main()
