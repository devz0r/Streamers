"""Compare precommitted conditional waiver alternatives with unchanged ESPN queues."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from grade_pickup_replay import YEARS, budgets, cr, inputs, lr, nflverse, season
from grade_rival_queues import BACKUP_FIELDS
from trace_espn import ROOT

FRESH = range(951, 963)


def backups(snap, requests):
    if not requests:
        return {}
    reserved = {p.player_id for p, _ in requests}
    cuts = Counter(c.player_id for _, c in requests)
    ranked = sorted(snap.free_agents, key=lambda p: (-lr._value(p), p.player_id))
    result = {}
    for primary, cut in requests:
        if cuts[cut.player_id] != 1:
            continue
        options = []
        for add in ranked:
            if lr._value(add) < lr._value(cut) + lr.UPGRADE:
                break
            if add.player_id in reserved or add.position != primary.position:
                continue
            if cr.sanity.move_problems(snap, add, cut):
                continue
            roster = [p for p in snap.my_team.roster if p.player_id != cut.player_id]
            if not cr.legal([*roster, add]):
                continue
            options.append((add, cut))
            reserved.add(add.player_id)
            if len(options) == 2:
                break
        if options:
            result[primary.player_id] = options
    return result


def run(job):
    folder, dest, year, start = job
    data = inputs(folder, "espn", year)
    cr.lineup.use_profile(data.cfg)
    history = budgets(pd.read_csv(ROOT / "reports/pickup_history.csv"), "espn")
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in range(start, start + 3):
            seed, mine = year * 1000 + i, i % lr.ESPN.n_teams
            first = cr.initial(data.rows[1], lr.ESPN, seed, mine)
            base = season(data, first, seed, mine, None, "engine", history)
            base.update(dict.fromkeys(BACKUP_FIELDS, 0))
            candidate = season(data, first, seed, mine, None, "engine", history, backup_policy=backups)
            candidate["arm"] = "backups"
            pd.DataFrame([base, candidate]).drop(columns="limit").to_csv(dest / f"{seed}.csv", index=False)
            print(seed, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    jobs = [(args.inputs, args.output, y, i) for i in FRESH[::3] for y in YEARS]
    with ProcessPoolExecutor(4) as executor:
        list(executor.map(run, jobs))
