"""Matched factorial replay of ESPN backup lineup and priority requirements."""
import argparse
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from grade_lineup_backups import ROOT, YEARS, Screen, backups, budgets, cr, inputs, lr, nflverse, path

FRESH = range(851, 881)
SWITCHES = {"neither": (False, False), "lineup": (True, False),
            "priority": (False, True), "both": (True, True)}
ARMS = ("engine", "backups", *SWITCHES)
CONTRASTS = (("lineup", "neither"), ("both", "priority"),
             ("priority", "neither"), ("both", "lineup"))


def memoized(decide):
    """Reuse only side-effect-free decisions on byte-identical boards within a draft."""
    cache = {}

    def choose(snap, cfg, key):
        board = pickle.dumps(snap, protocol=5)
        if (key, board) in cache:
            players = {p.player_id: p for p in snap.all_players()}
            return [(players[a], players[c]) for a, c in cache[key, board]]
        chosen = decide(snap, cfg, key)
        if board == pickle.dumps(snap, protocol=5):
            cache[key, board] = [(a.player_id, c.player_id) for a, c in chosen]
        return chosen

    return choose


def draft(data, history, i):
    seed, mine = data.year * 1000 + i, i % lr.ESPN.n_teams
    first = cr.initial(data.rows[1], lr.ESPN, seed, mine)
    policies = {"engine": None, "backups": backups}
    for name, (gain, price) in SWITCHES.items():
        policies[name] = Screen(data, require_gain=gain, charge_priority=price)
    rows, paths = [], []
    with patch.object(cr, "title_requests", memoized(cr.title_requests)):
        for arm, policy in policies.items():
            row, trace = path(data, first, seed, mine, history, arm, policy)
            wins = [(s["week"], s["player"], s["cut"]) for s in trace.stints]
            if wins not in paths:
                paths.append(wins)
            row["acquisition_path"] = paths.index(wins)
            rows.append(row)
    return pd.DataFrame(rows).drop(columns="limit")


def run(job):
    folder, dest, year, start = job
    data = inputs(folder, "espn", year)
    cr.lineup.use_profile(data.cfg)
    history = budgets(pd.read_csv(ROOT / "reports/pickup_history.csv"), "espn")
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in range(start, start + 2):
            seed = year * 1000 + i
            output = dest / f"{seed}.csv"
            if output.exists():
                continue
            frame = draft(data, history, i)
            frame.to_csv(output.with_suffix(".tmp"), index=False)
            output.with_suffix(".tmp").replace(output)
            print(seed, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    jobs = [(args.inputs, args.output, y, i) for i in FRESH[::2] for y in YEARS]
    with ProcessPoolExecutor(4) as executor:
        list(executor.map(run, jobs))
