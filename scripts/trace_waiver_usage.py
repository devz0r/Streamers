"""Trace acquired starters and one-window priority effects on archived ESPN paths."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from grade_espn_backups import FRESH, ROOT, YEARS, backups, budgets, cr, inputs, lr, nflverse, season
from grade_rival_queues import clear


def replacement(starter, lineup, roster, slots):
    """Keep all other starts, allowing flex reassignment. Never use outcomes."""
    fixed = [p for p in lineup if p.player_id != starter.player_id and p.position not in lr.UNIT_SLOTS]
    used = {p.player_id for p in lineup}
    eligible = [p for p in roster if p.player_id not in used and lr._plays(p)
                and len(lr.best_lineup([*fixed, p], slots)) == len(fixed) + 1]
    return max(eligible, key=lambda p: p.projection or 0., default=None)


def shadow(state, order, pool, queues, mine, options):
    branch = cr.State([copy(t) for t in state.teams], order.copy(), [])
    wire = {k: copy(p) for k, p in pool.items()}
    clear(branch, wire, queues, mine, conditional=True, backups=options)
    return {p.player_id for p in branch.teams[mine].roster}


def roll(order, i):
    order.remove(i)
    order.append(i)


class Trace:
    def __init__(self, points):
        self.points = points
        self.stints = []
        self.live = {}
        self.requests = []
        self.saved = self.free = None
        self.paid_week = self.backup_week = 0

    def before(self, week, state, pool, queues, mine, options):
        self.week, self.mine = week, mine
        if self.saved is None:
            self.saved, self.free = state.order.copy(), state.order.copy()
        self.start_order = state.order.copy()
        self.rotations = []
        held = {p.player_id for p in state.teams[mine].roster}
        for pid in set(self.live) - held:
            self.drop(pid)
        self.current = []
        if not queues[mine]:
            return
        results = {}
        for order in [self.saved, self.free]:
            if order != state.order and tuple(order) not in results:
                results[tuple(order)] = shadow(state, order, pool, queues, mine, options)
        for add, cut in queues[mine]:
            row = dict(week=week, player=add.player_id, position=add.position, cut=cut.player_id,
                       rank=state.order.index(mine)+1, paid_week=self.paid_week,
                       backup_week=self.backup_week, projection=add.projection or 0.)
            for key, order in [("saved", self.saved), ("free", self.free)]:
                row[key + "_rank"] = order.index(mine)+1
                if order != state.order:
                    row[key] = int(add.player_id in results[tuple(order)])
            self.current.append(row)

    def drop(self, pid):
        if pid in self.live:
            self.live.pop(pid)["dropped"] = self.week

    def win(self, i, add, cut, level):
        self.rotations.append((i, level))
        if i == self.mine:
            self.drop(cut.player_id)
            row = dict(week=self.week, player=add.player_id, cut=cut.player_id, position=add.position,
                       depth=level, dropped=0, last=self.week, games=0, starts=[])
            self.stints.append(row)
            self.live[add.player_id] = row

    def after(self, snap, lineup, played):
        held = {p.player_id for p in snap.my_team.roster}
        for row in self.current:
            row["actual"] = int(row["player"] in held)
            for key in ("saved", "free"):
                row.setdefault(key, row["actual"])
            self.requests.append(row)
        if any(i == self.mine for i, _ in self.rotations):
            self.saved = self.start_order.copy()
            self.paid_week = self.week
        for i, level in self.rotations:
            if i != self.mine:
                roll(self.saved, i)
                roll(self.free, i)
            elif level == 0:
                roll(self.free, i)
                self.backup_week = 0
            else:
                self.backup_week = self.week
        for row in self.live.values():
            row["last"] = self.week
            row["games"] += int(played)
        if not played:
            return
        for p in lineup:
            if p.player_id not in self.live:
                continue
            alt = replacement(p, lineup, snap.my_team.roster, snap.starting_slots)
            points = self.points.get((self.week, p.player_id), 0.)
            self.live[p.player_id]["starts"].append([
                self.week, points, alt.player_id if alt else None,
                self.points.get((self.week, alt.player_id), 0.) if alt else None])


def run(job):
    folder, dest, year, start = job
    data = inputs(folder, "espn", year)
    cr.lineup.use_profile(data.cfg)
    history = budgets(pd.read_csv(ROOT / "reports/pickup_history.csv"), "espn")
    archive = pd.read_csv(ROOT / "reports/espn_backups.csv").set_index(["seed", "arm"])
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in range(start, start + 3):
            seed, mine = year * 1000 + i, i % lr.ESPN.n_teams
            first = cr.initial(data.rows[1], lr.ESPN, seed, mine)
            for arm, policy in [("engine", None), ("backups", backups)]:
                trace = Trace(data.points)
                result = season(data, first, seed, mine, None, "engine", history, backup_policy=policy, audit=trace)
                for field, value in archive.loc[(seed, arm)].items():
                    if result.get(field, 0) != value:
                        raise ValueError((seed, arm, field, result.get(field), value))
                for row in trace.stints:
                    row["starts"] = json.dumps(row["starts"], separators=(",", ":"))
                for name, rows in [("stints", trace.stints), ("priority", trace.requests)]:
                    pd.DataFrame(rows).assign(seed=seed, arm=arm).to_csv(
                        dest / f"{name}-{seed}-{arm}.csv", index=False)
                print(seed, arm, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as executor:
        list(executor.map(run, [(args.inputs, args.output, y, i) for i in FRESH[::3] for y in YEARS]))
