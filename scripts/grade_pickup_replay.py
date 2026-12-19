"""Replay new paired drafts with empirical weekly rival pickup budgets."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from grade_rival_queues import YEARS, cr, inputs, lr, nflverse, season

DRAFTS = range(801, 825)


def budgets(frame, profile):
    d = frame[frame.profile == profile].sort_values("week")
    if list(d.week) != list(range(8, 16)):
        raise ValueError("Missing or duplicate week")
    history = [list(map(int, s.split())) for s in d.counts]
    for sizes, row in zip(history, d.itertuples()):
        if (len(sizes) != lr.FORMATS[profile].n_teams - 1 or min(sizes) < 0
                or sum(sizes) != row.held + row.confirmed - row.overlap):
            raise ValueError("Invalid pickup counts")
    return history


def run(job):
    folder, dest, profile, year, history, start = job
    data = inputs(folder, profile, year)
    fmt = lr.FORMATS[profile]
    cr.lineup.use_profile(data.cfg)
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in range(start, start + 4):
            seed, mine = year * 1000 + i, i % fmt.n_teams
            path = dest / f"{profile}-{seed}.csv"
            if path.exists():
                continue
            first = cr.initial(data.rows[1], fmt, seed, mine)
            rows = [season(data, first, seed, mine, None, arm, history) for arm in ("engine", "volume")]
            frame = pd.DataFrame(rows).drop(columns="limit")
            frame.to_csv(path.with_suffix(".tmp"), index=False)
            path.with_suffix(".tmp").replace(path)
            print(profile, seed, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("history", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    observed = pd.read_csv(args.history)
    jobs = [(args.inputs, args.output, p, y, budgets(observed, p), i)
            for i in DRAFTS[::4] for p in lr.FORMATS for y in YEARS]
    with ProcessPoolExecutor(4) as executor:
        list(executor.map(run, jobs))
