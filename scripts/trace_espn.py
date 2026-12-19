"""Trace matched optional claims without changing the historical engine path."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from grade_pickup_replay import DRAFTS, YEARS, budgets, cr, inputs, lr, nflverse, season
from grade_rival_queues import clear, volume_requests
from streamer.roster.title_moves import claim_bar

ROOT = Path(__file__).resolve().parents[1]


def shadow(state, pool, queues, mine, requests):
    # acquire replaces the team's roster and updates the acquired pool player.
    branch = cr.State([copy(t) for t in state.teams], state.order.copy(), [])
    wire = {k: copy(p) for k, p in pool.items()}
    clear(branch, wire, {**queues, mine: requests}, mine, conditional=True)
    return {p.player_id for p in branch.teams[mine].roster}


def priority_blocked(m):
    return (m.drop is not None and not m.how and m.verdict in ("lean", "wait")
            and m.net < claim_bar(m.add, m.noise) <= m.net + m.priority_cost)


class Audit:
    def __init__(self, seed, points):
        self.seed = seed
        self.points = points
        self.rows = []

    def review(self, snap, report, selected):
        self.blocked = {m.add.player_id for m in report.title_moves if priority_blocked(m)}
        return selected

    def observe(self, week, snap, state, pool, queues, mine):
        strategies = {"engine": queues[mine], "volume": volume_requests(snap, None, None)}
        won = {name: shadow(state, pool, queues, mine, q) for name, q in strategies.items()}
        def score(p):
            return round(sum(self.points.get((w, p.player_id), 0.)
                             for w in range(week, min(week + 3, 18))), 4)
        for name, q in strategies.items():
            other = "engine" if name == "volume" else "volume"
            for j, pair in enumerate(q or [None]):
                row = dict(seed=self.seed, week=week, policy=name, request=j + 1 if pair else 0,
                           priority=state.order.index(mine) + 1, budget_blocks=len(self.blocked),
                           engine_idle=int(not strategies["engine"]))
                if pair:
                    add, cut = pair
                    row.update(add=add.player_id, cut=cut.player_id, position=add.position,
                               cut_position=cut.position, won=int(add.player_id in won[name]),
                               unique_win=int(add.player_id in won[name] - won[other]),
                               blocked=int(add.player_id in self.blocked),
                               upgrade=round(lr._value(add) - lr._value(cut), 4),
                               added_points=score(add), cut_points=score(cut))
                self.rows.append(row)


def run(job):
    folder, dest, year, start = job
    data = inputs(folder, "espn", year)
    cr.lineup.use_profile(data.cfg)
    observed = budgets(pd.read_csv(ROOT / "reports/pickup_history.csv"), "espn")
    prior = pd.read_csv(ROOT / "reports/pickup_replay.csv")
    prior = prior[(prior.profile == "espn") & (prior.arm == "engine")].set_index("seed")
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in range(start, start + 4):
            seed, mine = year * 1000 + i, i % lr.ESPN.n_teams
            first = cr.initial(data.rows[1], lr.ESPN, seed, mine)
            audit = Audit(seed, data.points)
            result = season(data, first, seed, mine, None, "engine", observed,
                            review=audit.review, observe=audit.observe)
            for key, value in prior.loc[seed].items():
                if value != result[key]:
                    raise ValueError((seed, key, value, result[key]))
            pd.DataFrame(audit.rows).to_csv(dest / f"{seed}.csv", index=False)
            print(seed, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as executor:
        list(executor.map(run, [(args.inputs, args.output, y, i) for i in DRAFTS[::4] for y in YEARS]))
