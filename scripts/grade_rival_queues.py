"""Matched one- and three-request rival scenarios on fresh championship drafts."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from grade_championship import WEEKS, YEARS, cr, inputs, lr, nflverse
from grade_claim_volume import requests as volume_requests

DRAFTS = range(701, 709)
FIELDS = ("made", "title", "windows", "submitted", "contested", "won", "lost", "illegal",
          "rival_windows", "rival_multi", "rival_requests", "rival_wins", "rival_repeat")


def rival_queue(snap, team, noise, limit):
    protected = lr.best_lineup(team.roster, snap.starting_slots)
    candidates = sorted(snap.free_agents, key=lambda p: -lr._value(p) * noise[p.player_id])
    queue = []
    for p in candidates:
        if p.is_long_term_out or lr._value(p) < lr.UPGRADE:
            continue
        cut = lr._droppable(team.roster, p, protected)
        if cut and lr._value(p) >= lr._value(cut) + lr.UPGRADE:
            queue.append((p, cut))
            protected.append(cut)
            if len(queue) == limit:
                break
    return queue


def alternatives(snap, team, noise, budget):
    """Reserve primary targets first, then attach two fallback choices per cut."""
    if not budget:
        return []
    primary = rival_queue(snap, team, noise, budget)
    used = {p.player_id for p, _ in primary}
    ranked = sorted(snap.free_agents, key=lambda p: -lr._value(p) * noise[p.player_id])
    queue = []
    for add, cut in primary:
        queue.append((add, cut))
        backups = 0
        for p in ranked:
            if (p.player_id not in used and not p.is_long_term_out and p.position == add.position
                    and lr._value(p) >= lr._value(cut) + lr.UPGRADE):
                queue.append((p, cut))
                used.add(p.player_id)
                backups += 1
                if backups == 2:
                    break
    return queue


def sample_week(history, key, mine):
    rng = np.random.default_rng([key, 1000])
    sizes = rng.permutation(history[rng.integers(len(history))])
    return dict(zip((i for i in range(len(sizes) + 1) if i != mine), sizes))


BACKUP_FIELDS = ("covered", "planned", "activated", "attempts", "rescued", "second_wins",
                 "backup_lost", "backup_illegal")


def clear(state, pool, queues, mine, *, conditional=False, backups=None, on_win=None):
    """Process one successful request per turn, skipping failed requests in place."""
    counts = Counter(p.player_id for q in queues.values() for p, _ in q)
    stats = state.stats
    pending = {i: list(q) for i, q in queues.items()}
    # Only enqueue an alternative after the preceding target was taken.
    fallback = {}
    depth = {}
    for target, options in (backups or {}).items():
        stats["covered"] += 1
        stats["planned"] += len(options)
        for j, option in enumerate(options, 1):
            fallback[target] = option
            target = option[0].player_id
            depth[target] = j
    for i, q in queues.items():
        if i == mine:
            stats["windows"] += 1
            stats["submitted"] += len(q)
            stats["contested"] += sum(counts[p.player_id] > 1 for p, _ in q)
        else:
            stats["rival_windows"] += 1
            stats["rival_multi"] += int(len(q) > 1)
            stats["rival_requests"] += len(q)
    wins = Counter()
    while any(pending.values()):
        i = next(t for t in state.order if pending.get(t))
        add, cut = pending[i].pop(0)
        level = depth.get(add.player_id, 0) if i == mine else 0
        if level:
            stats["attempts"] += 1
            stats["submitted"] += 1
            stats["contested"] += int(counts[add.player_id] > 0)
        if add.player_id not in pool:
            if i == mine:
                stats["lost"] += 1
                if level:
                    stats["backup_lost"] += 1
                if add.player_id in fallback:
                    option = fallback[add.player_id]
                    if level:
                        pending[i].insert(0, option)
                    else:
                        stats["activated"] += 1
                        pending[i].append(option)
        elif cr.acquire(state.teams[i], pool, add, cut):
            if on_win is not None:
                on_win(i, add, cut, level)
            state.order.remove(i)
            state.order.append(i)
            wins[i] += 1
            if level:
                stats["rescued"] += 1
                stats["second_wins"] += int(level == 2)
            if conditional and i != mine:
                pending[i] = [(p, c) for p, c in pending[i] if c.player_id != cut.player_id]
        elif i == mine:
            stats["illegal"] += 1
            if level:
                stats["backup_illegal"] += 1
    stats["won"] += wins[mine]
    stats["rival_wins"] += sum(wins.values()) - wins[mine]
    stats["rival_active"] += sum(i != mine and n > 0 for i, n in wins.items())
    stats["rival_repeat"] += sum(n > 1 for i, n in wins.items() if i != mine)


def season(data, first, seed, mine, limit, arm, history=None, *, review=None, observe=None, backup_policy=None, audit=None):
    state = deepcopy(first)
    stats = state.stats
    for w in WEEKS:
        key = seed * 100 + w
        snap, pairs, active = cr.board(state, data.rows[w], w, data.year, data.cfg, data.bye)
        if w == 15:
            state.seeds = cr.playoff_state(snap, data.cfg).seeds
            stats["made"] = int(mine in active)
        if w > 1:
            pool = {p.player_id: p for p in snap.free_agents}
            cr.coverage(snap, [i for i in state.order if i in active], pool)
            queues = {}
            budgets = sample_week(history, key, mine) if history is not None else {}
            # Draw over the whole player list before subsetting to the current wire.
            ids = sorted(p.player_id for p in data.rows[w])
            for i in sorted(active):
                if i == mine:
                    decide = cr.title_requests if arm == "engine" else volume_requests
                    queues[i] = (decide(snap, data.cfg, key) if review is None else
                                 cr.title_requests(snap, data.cfg, key, review=review))
                else:
                    rng = np.random.default_rng([key, i])
                    noise = dict(zip(ids, rng.lognormal(-.5 * .15**2, .15, len(ids))))
                    if history is None:
                        queues[i] = rival_queue(snap, state.teams[i], noise, limit)
                    else:
                        k = int(budgets[i])
                        stats["desired"] += k
                        stats["participating"] += int(k > 0)
                        stats["multiple"] += int(k > 1)
                        queues[i] = alternatives(snap, state.teams[i], noise, k)
            if observe is not None and mine in active:
                observe(w, snap, state, pool, queues, mine)
            options = backup_policy(snap, queues[mine]) if backup_policy and mine in active else None
            watching = audit is not None and mine in active
            if watching:
                audit.before(w, state, pool, queues, mine, options)
            clear(state, pool, queues, mine, conditional=history is not None, backups=options,
                  on_win=audit.win if watching else None)
        cr.check(state)
        sides = cr.starters(snap, pairs, active, data.units[w], mine, True, key, stats)
        if audit is not None and w > 1 and mine in active:
            audit.after(snap, sides[mine], any(mine in pair for pair in pairs))
        cr.settle(state, w, pairs, sides, data.points, mine)
    team = state.teams[mine]
    if team.wins + team.losses + team.ties != 14 or len(state.results) != 5:
        raise ValueError("Unfinished draft")
    extra = () if history is None else ("desired", "participating", "multiple", "rival_active")
    if backup_policy:
        extra += BACKUP_FIELDS
    return dict(profile=data.cfg.profile, season=data.year, seed=seed, seat=mine, limit=limit, arm=arm,
                wins=team.wins + team.ties / 2, points=team.points_for, **{k: stats[k] for k in FIELDS + extra})


def run(job):
    folder, dest, profile, year = job
    data = inputs(folder, profile, year)
    fmt = lr.FORMATS[profile]
    cr.lineup.use_profile(data.cfg)
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in DRAFTS:
            seed, mine = year * 1000 + i, i % fmt.n_teams
            first = cr.initial(data.rows[1], fmt, seed, mine)
            for limit in (3, 1):
                path = dest / f"{profile}-{seed}-{limit}.csv"
                if path.exists():
                    continue
                frame = pd.DataFrame([season(data, first, seed, mine, limit, arm)
                                      for arm in ("volume", "engine")])
                frame.to_csv(path.with_suffix(".tmp"), index=False)
                path.with_suffix(".tmp").replace(path)
                print(profile, seed, limit, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as executor:
        list(executor.map(run, [(args.inputs, args.output, p, y) for p in lr.FORMATS for y in YEARS]))
