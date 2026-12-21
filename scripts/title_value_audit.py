"""Post-draft sensitivity on frozen ADP rosters. No player truth enters the draft."""

import argparse
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from audit_title_search import actuals, fd, grade_room, room_forecast, td


def substitute(prior, labels):
    return {
        "prior": prior,
        "rate_only": {
            pid: (labels[pid][0] if labels[pid][1] > 0 else rate, prob)
            for pid, (rate, prob) in prior.items()
        },
        "weeks_only": {pid: (rate, labels[pid][1]) for pid, (rate, _) in prior.items()},
        "hindsight": labels,
    }


def run(task):
    folder, profile, year, pool, _, estimates = task
    data = fd.inputs(folder, profile, year)
    dr = fd.dr
    dr.cr.lineup.use_profile(data.cfg)
    fmt = dr.lr.FORMATS[profile]
    players = [dr.PlayerRow(k, k, pos) for k, (pos, _, _) in pool.items() if pos in fd.SKILL]
    models = substitute(estimates, actuals(data, estimates))
    out = []
    with patch.object(fd.nflverse, "games_frame", lambda cfg: data.games):
        for weight in (0.35, 0.65):
            for mine in range(fmt.n_teams):
                seed = year * 10000 + mine
                ids, units = fd.draft(pool, profile, seed, mine, weight, "adp")
                state = dr.cr.from_draft(players, fmt, seed, mine, ids)
                dr.season_result(state, data, mine, True, units)
                for name, values in models.items():
                    search = td.Search(pool, values, profile, mine, seed + 3000000)
                    probs = room_forecast(search, ids, units, seed)
                    out.append(
                        dict(
                            profile=profile,
                            season=year,
                            weight=weight,
                            seat=mine + 1,
                            model=name,
                            **grade_room(state, probs),
                        )
                    )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    tasks = td.study_tasks(a.public, a.root, a.status, a.weekly)
    d = pd.DataFrame([row for task in tasks for row in run(task)])
    d.to_csv(a.output, index=False, mode="x")
