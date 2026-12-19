"""Paired lineup decisions using locally generated championship replay inputs."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import logging
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from audit_weekly_projections import calendar, observations
from grade_championship import inputs, cr, lr, nflverse
from streamer.roster import lineup


def totals(players, points):
    values = [points.get(p.player_id, np.nan) for p in players]
    return round(float(np.nansum(values)), 6), bool(np.isfinite(values).all())


def decide(roster, slots, opponent, seed, draws, verification=None):
    def run(n, key):
        return lineup.optimise(roster, slots, opponent, n_sims=n, seed=key, opponent_mode="ideal")

    opt = run(draws, seed)
    a, b = opt.best_ev, opt.best_win
    if set(opt.opp_ids) != {p.player_id for p in opponent}:
        raise ValueError("Opponent changed")
    changed = a.player_ids != b.player_ids
    evidence = dict(changed=changed, ev_prob=a.win_probability, win_prob=b.win_probability,
                    cost=a.expected-b.expected, repeat=False, edge_check=np.nan,
                    swaps=bool(lineup.swap_pairs(a.starters, roster) or lineup.swap_pairs(b.starters, roster)))

    def margin(result):
        indices = [opt.sample_ids.index(pid) for pid in sorted(result.player_ids)]
        return opt.samples[:, indices].sum(axis=1) - opt.opp_samples

    evidence["risk"] = margin(b).std() - margin(a).std()
    if changed:
        if verification:
            evidence.update(verification(roster, opponent, a, b, seed))
        second = run(20000, seed + 1000000000)
        evidence["repeat"] = second.best_win.player_ids == b.player_ids
        # Fresh, fixed-starter estimate of the original decision, independent of selection.
        players = roster + opponent
        x = lineup.sample_points(players, 20000, np.random.default_rng(seed + 2000000000))
        opp = x[:, len(roster):].sum(axis=1)

        def chance(result):
            score = x[:, [i for i, p in enumerate(roster) if p.player_id in result.player_ids]].sum(axis=1)
            return (score > opp).mean() + .5*(score == opp).mean()

        evidence["edge_check"] = chance(b) - chance(a)
    return evidence, [p for _, p in a.flat()], [p for _, p in b.flat()]


def run(task, verification=None):
    folder, profile, year, draws = task
    logging.disable(logging.WARNING)
    data = inputs(folder, profile, year)
    cfg = data.cfg
    lineup.use_profile(cfg)
    fmt = lr.FORMATS[profile]
    obs = observations(cfg, year, calendar(cfg.raw_dir, year)).dropna(subset=["score"])
    if obs.duplicated(["week", "player"]).any():
        raise ValueError("Ambiguous scores")
    rows = []
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        offsets = range(1301, 1303 if draws == 20000 else 1309)
        if verification:
            offsets = range(1501, 1503 if draws == 20000 else 1505)
        for offset in offsets:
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
                points = obs[obs.week == w].set_index("player").score.to_dict()
                points.update({p.player_id: data.points[w, p.player_id] for p in data.units[w]})
                for i, j in pairs + [(b, a) for a, b in pairs]:
                    key = dict(profile=profile, year=year, draft=offset, week=w, seat=i)
                    if min(len(sides[i]), len(sides[j])) < sum(slots.values()):
                        rows.append(dict(**key, short=True))
                        continue
                    roster = [p for p in snap.teams[i].roster if lr._plays(p)] + sides[i][-2:]
                    evidence, ev, win = decide(roster, slots, sides[j], seed*256 + w*16+i, draws, verification)
                    totals_by_arm = [totals(ps, points) for ps in (ev, win, sides[j])]
                    scores, complete = zip(*totals_by_arm)
                    rows.append(dict(**key, **evidence, short=False, complete=all(complete),
                                     ev_score=scores[0], win_score=scores[1], opponent=scores[2]))
                cr.settle(state, w, pairs, sides, data.points, 0)
            print(profile, year, offset, len(rows), flush=True)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--draws", type=int, choices=(4000, 20000), default=4000)
    args = parser.parse_args()
    tasks = [(args.folder, p, y, args.draws) for p in ("espn", "yahoo") for y in range(2022, 2026)]
    with ProcessPoolExecutor(4) as pool:
        pd.concat(list(pool.map(run, tasks))).to_csv(args.out, index=False, float_format="%.9f",
                                                     compression={"method": "gzip", "mtime": 0})
