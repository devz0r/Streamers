"""Compare waiver forecasts and replay their effect on multi-claim ordering.

Use trusted local pickle caches only. Results contain aggregate draft outcomes
and anonymous forecast rows, never league membership or player identifiers.
"""
import argparse
import copy
import pickle
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from streamer.config import get_config
from streamer.league.model import breaks_limit
from streamer.roster import competition as comp, league_replay as lr, lineup, ros_backtest, sanity
from streamer.roster.projections import load_history
from streamer.roster.title_moves import TitleEngine
from streamer.roster.waiver_plans import PlanFinder, _keeps_minimums

WEEKS = (3, 6, 9, 12)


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


def before(snap):
    order = sorted(range(len(snap.teams)), key=lambda j: snap.teams[j].waiver_rank)
    for j in order:
        fill(snap.teams[j].roster, snap.free_agents, snap.starting_slots)
    snap.rules.update(waiver="priority", waiver_order="rolling", position_limits=lr.CAPS)
    for p in snap.free_agents:
        p.on_waivers = True
    return order


def after(snap, prior):
    counts, owners, held = {}, {}, []
    for t, old in zip(snap.teams, prior):
        ids = [p.player_id for p in t.roster]
        counts[t.team_id] = len(set(ids) - old)
        owners.update(dict.fromkeys(ids, t.team_id))
        held.append(ids)
    assert len(owners) == sum(map(len, held))
    return held, counts


def labels(snap, order, team, window):
    """Clear a copy with no optional request by us to reveal rival outcomes."""
    other = copy.copy(snap)
    other.teams = [copy.copy(t) for t in snap.teams]
    for t in other.teams:
        t.roster = list(t.roster)
    clear(other, order, team, ())
    owners = dict.fromkeys(window.pids)
    for t in other.teams:
        owners.update({p.player_id: t.team_id for p in t.roster})
    return window.labels(owners)


def play(inputs, seed, batch):
    season, weekly, points, byes, cfg, fmt = inputs
    return lr.play(season, seed, weekly, points, byes, cfg, fmt=fmt, checkpoints=(),
                   win_sims=50, waiver_round=batch)


def train(inputs):
    year, *_, fmt = inputs
    windows = []

    def batch(snapshot):
        nonlocal activity
        snap = snapshot(team)
        prior = [{p.player_id for p in t.roster} for t in snap.teams]
        order = before(snap)
        if snap.week in WEEKS:
            w = comp.features(snap, activity, {})
            windows.append((year, w, labels(snap, order, team, w)))
        order, _ = clear(snap, order, None, ())
        held, activity = after(snap, prior)
        return held, order

    for i in range(301, 305):
        team = i % fmt.n_teams
        activity = {}
        play(inputs, year * 1000 + i, batch)
    return windows


def inputs(profile, year, cache):
    cfg = get_config(profile)
    lineup.use_profile(cfg)
    if year == 2021 and not cache.exists():
        from streamer.roster import projections
        hist = projections._read_history(cfg, [2019, 2020, 2021], 2021)
        if set(hist.season) != {2019, 2020, 2021}:
            raise ValueError("Incomplete seed projection history")
        r, inj = ros_backtest.rosters(cfg, 2021), ros_backtest.injuries(cfg, 2021)
        weekly = {(2021, w): ros_backtest.project(
            hist, cfg, 2021, w, ros_backtest.statuses(r, inj, w), lines=True) for w in range(1, 18)}
        cache.write_bytes(pickle.dumps(weekly))
    elif not cache.exists():
        from grade_league_odds import weekly_projections
        weekly = weekly_projections(cfg, str(cache))
    else:
        weekly = pickle.loads(cache.read_bytes())
    weeks = list(range(1, 18))
    rows = {w: weekly[year, w] for w in weeks}
    points = lr.points_by_week(load_history(cfg), year)
    byes = ros_backtest.byes(pd.read_parquet(cfg.raw_dir / "schedules.parquet"), year, weeks)
    return year, rows, points, byes, cfg, lr.FORMATS[profile]


def fit_replay(profile, year, folder):
    history = []
    for earlier in range(2021, year):
        history.extend(pickle.loads((folder / f"training-{profile}-{earlier}.pkl").read_bytes()))
    return {key: comp.fit(history, year, key) for key in comp.COLUMNS}


ARMS = ("Current", "Own", "Demand", "Full")


def reorder(plan, odds):
    trial = copy.copy(plan)
    trial.moves = list(plan.moves)
    proxy = SimpleNamespace(priority_waivers=True, claim_odds=lambda p: odds[p.player_id])
    PlanFinder._claim_order(SimpleNamespace(engine=proxy), trial)
    return trial.moves


def decide(snap, cfg, seed, sims, window, models):
    engine = TitleEngine(snap, cfg, n_sims=sims, candidates=8, drops=2, seed=seed)
    moves = engine.moves(5)
    plans = [p for p in PlanFinder(engine, moves).find(3) if p.verdict == "plan"]
    plan = max(plans, key=lambda p: p.gain, default=None)
    best = next(([(m.add, m.drop)] for m in sorted(moves, key=lambda m: -m.gain_now)
                 if m.verdict == "claim" and not m.how and not m.watch
                 and not sanity.move_problems(snap, m.add, m.drop)), [])
    current = plan.moves if plan else best
    pools = {a.player_id for a, _ in current}
    check = engine.confirmation() if current else engine
    estimates = {key: comp.predict(window, key, fit) for key, fit in models.items()}
    records = []
    pool = {p.player_id: p for p in snap.free_agents}
    for i, pid in enumerate(window.pids):
        if pid not in pools and not window.top[i]:
            continue
        now = check.claim_odds(pool[pid])
        row = dict(i=i, recommended=pid in pools, top=window.top[i], Current=now[0], Current_ahead=now[1])
        for key, preds in estimates.items():
            row[key], row[key + "_ahead"] = preds[i]
        records.append(row)
    choices = {arm: current for arm in ARMS}
    if plan and pools.issubset(window.pids):
        for key in ARMS[1:]:
            choices[key] = reorder(plan, dict(zip(window.pids, estimates[key])))
    return choices, records, len(pools - set(window.pids))


def grade(data, models, i, sims):
    year, _, _, _, cfg, fmt = data
    team, week, seed = i % fmt.n_teams, WEEKS[i % len(WEEKS)], 1000 * year + i
    state = None
    decisions, forecasts, results, seen = {}, [], [], {}

    def batch(snapshot):
        nonlocal activity, state
        snap = snapshot(team)
        prior = [{p.player_id for p in t.roster} for t in snap.teams]
        order = before(snap)
        active = snap.week == week
        if active:
            same = (tuple(order), tuple(map(frozenset, prior)), tuple(p.player_id for p in snap.free_agents))
            if state is None:
                state = same
                window = comp.features(snap, activity, {})
                queues, observations, missing = decide(snap, cfg, seed, sims, window, models)
                decisions.update(queues)
                row["unsupported"] = missing
                y = labels(snap, order, team, window)
                actual = comp.targets(window, y)
                for r in observations:
                    j = r.pop("i")
                    assert y[j] >= 0
                    forecasts.append(dict(year=year, week=week, seed=seed, any=actual[j, 0],
                                          ahead=actual[j, 1], **r))
            assert state == same
        new_order, won = clear(snap, order, team if active else None, decisions[arm] if active else ())
        if active:
            row.update(landed=len(won), first=int(0 in won))
        held, activity = after(snap, prior)
        return held, new_order

    def key(which):
        return tuple((a.player_id, b.player_id) for a, b in decisions[which])

    for arm in ARMS:
        activity = {}
        row = {}
        if arm != "Current" and key(arm) in seen:
            row = dict(seen[key(arm)])
        else:
            final = play(data, seed, batch).finals
            row.update(wins=final["wins"][team], playoffs=int(team in final["made"]),
                       title=int(final["champion"] == team))
            seen[key(arm)] = row
        row["unsupported"] = seen[key("Current")]["unsupported"]
        results.append(dict(year=year, week=week, seed=seed, arm=arm, requests=len(key(arm)),
                            changed=int(key(arm) != key("Current")), **row))
    return results, forecasts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=lr.FORMATS)
    parser.add_argument("year", type=int)
    parser.add_argument("cache", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--leagues", type=int, default=16)
    parser.add_argument("--sims", type=int, default=1200)
    args = parser.parse_args()
    data = inputs(args.profile, args.year, args.cache)
    suffix = f"{args.profile}-{args.year}"
    if args.train:
        args.folder.mkdir(exist_ok=True, parents=True)
        (args.folder / f"training-{suffix}.pkl").write_bytes(pickle.dumps(train(data)))
        return
    models = fit_replay(args.profile, args.year, args.folder)
    results, scores = [], []
    for i in range(201, 201 + args.leagues):
        rows, forecasts = grade(data, models, i, args.sims)
        results.extend(rows)
        scores.extend(forecasts)
        pd.DataFrame(results).to_csv(args.folder / f"results-{suffix}.csv", index=False)
        pd.DataFrame(scores).to_csv(args.folder / f"scores-{suffix}.csv", index=False)
        print(suffix, i, flush=True)


if __name__ == "__main__":
    main()
