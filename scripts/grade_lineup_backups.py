"""Replay a precommitted lineup screen for conditional ESPN waiver claims."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from grade_espn_backups import BACKUP_FIELDS, ROOT, YEARS, backups, budgets, cr, inputs, lr, nflverse, season
from trace_waiver_usage import Trace

FRESH = range(971, 983)
WEIGHTS = (1., .75, .5)
COUNTS = ("considered", "rejected_depth", "rejected_gain", "rejected_priority")


def projected(p, week, now, byes):
    if week == now:
        return p
    if (week in byes.get(p.team, ()) or p.is_long_term_out
            or (p.return_week is not None and week < p.return_week)):
        return None
    future = copy(p)
    future.projection = p.ros_value or 0.
    future.on_bye = False
    future.status = ""
    return future


def lineup(roster, slots, week, now, byes):
    available = [q for p in roster if (q := projected(p, week, now, byes)) is not None]
    starters = lr.best_lineup(available, slots)
    return len(starters), sum(p.projection for p in starters)


def gain(snap, add, cut, byes, fantasy_bye):
    roster = snap.my_team.roster
    updated = [p for p in roster if p.player_id != cut.player_id] + [add]
    total = 0.
    for step, weight in enumerate(WEIGHTS):
        week = snap.week + step
        if week > lr.LAST_WEEK or (step == 0 and fantasy_bye):
            continue
        n, before = lineup(roster, snap.starting_slots, week, snap.week, byes)
        m, after = lineup(updated, snap.starting_slots, week, snap.week, byes)
        if m < n:
            return None
        total += weight * (after - before)
    return total


def premium(rank, size, week):
    return lr.UPGRADE * (size - rank) / (size - 1) * min(1., (lr.LAST_WEEK - week) / 2)


class Screen:
    def __init__(self, data, *, require_gain=True, charge_priority=True):
        self.require_gain = require_gain
        self.charge_priority = charge_priority
        self.cfg = data.cfg
        self.byes = {team: set(weeks) for team, weeks in data.bye.items()}
        if data.year == 2022:
            for team in ("BUF", "CIN"):
                self.byes.get(team, set()).discard(17)
        self.counts = Counter()

    def __call__(self, snap, requests):
        candidates = backups(snap, requests)
        if not candidates:
            return {}
        bye = (snap.week == 15 and snap.my_team.team_id in cr.playoff_state(snap, self.cfg).bye_ids)
        price = premium(snap.my_team.waiver_rank, len(snap.teams), snap.week)
        floor = lr.UPGRADE if self.require_gain else 0.
        result = {}
        for target, choices in candidates.items():
            accepted = []
            for add, cut in choices:
                self.counts["considered"] += 1
                edge = gain(snap, add, cut, self.byes, bye)
                if edge is None:
                    self.counts["rejected_depth"] += 1
                elif self.require_gain and edge < floor:
                    self.counts["rejected_gain"] += 1
                elif self.charge_priority and price > 0 and edge < floor + price:
                    self.counts["rejected_priority"] += 1
                else:
                    accepted.append((edge, (add, cut)))
            if accepted:
                result[target] = [pair for _, pair in sorted(accepted, key=lambda x: -x[0])]
        return result


def path(data, first, seed, mine, history, arm, policy):
    audit = Trace(data.points)
    row = season(data, first, seed, mine, None, "engine", history, backup_policy=policy, audit=audit)
    if policy is None:
        row.update(dict.fromkeys(BACKUP_FIELDS, 0))
    stints = [s for s in audit.stints if s["depth"]]
    if len(stints) != row["rescued"]:
        raise ValueError("Unmatched backup acquisitions")
    starts = [start for s in stints for start in s["starts"]]
    paired = [points - alt for _, points, _, alt in starts if alt is not None]
    row.update(arm=arm, ever_started=sum(bool(s["starts"]) for s in stints),
               starts=len(starts), paired=len(paired), points_over_bench=round(sum(paired), 6))
    row.update({k: policy.counts[k] if isinstance(policy, Screen) else 0 for k in COUNTS})
    return row, audit


def run(job):
    folder, dest, year, start = job
    data = inputs(folder, "espn", year)
    cr.lineup.use_profile(data.cfg)
    history = budgets(pd.read_csv(ROOT / "reports/pickup_history.csv"), "espn")
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in range(start, start + 3):
            seed, mine = year * 1000 + i, i % lr.ESPN.n_teams
            first = cr.initial(data.rows[1], lr.ESPN, seed, mine)
            rows = []
            for arm, policy in [("engine", None), ("backups", backups), ("screen", Screen(data))]:
                row, _ = path(data, first, seed, mine, history, arm, policy)
                rows.append(row)
                print(seed, arm, flush=True)
            pd.DataFrame(rows).drop(columns="limit").to_csv(dest / f"{seed}.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as executor:
        list(executor.map(run, [(args.inputs, args.output, y, i) for i in FRESH[::3] for y in YEARS]))
