"""Reserve two independent samples to verify and then audit a selected lineup."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

import replay_lineup_choices as replay
from streamer.roster import lineup


def estimate(credit, k):
    """Calibrated difference and paired delta-method standard error."""
    p = np.clip(credit.mean(axis=1), 1e-6, 1-1e-6)
    z = norm.ppf(p)
    slopes = k * norm.pdf(k*z) / norm.pdf(z)
    influence = slopes[1]*credit[1] - slopes[0]*credit[0]
    return float(np.diff(norm.cdf(k*z))[0]), float(influence.std(ddof=1)/np.sqrt(len(influence)))


def verify(roster, opponent, ev, win, seed, draws, stream):
    players = roster + opponent
    index = {p.player_id: i for i, p in enumerate(players)}
    if len(index) != len(players):
        raise ValueError("Duplicate player")
    rng = np.random.default_rng([seed, stream, 1501])
    sits = np.zeros((draws, len(players)), dtype=bool)
    x = lineup.sample_points(players, draws, rng, sits=sits)
    lineups = [ev.starters, win.starters]
    totals = lineup._totals(lineups, x, index) + lineup._swap_totals(lineups, x, sits, index, roster)
    opp = x[:, len(roster):].sum(axis=1)
    return estimate((totals > opp) + .5*(totals == opp), lineup.win_shrink())


def check(roster, opponent, a, b, seed):
    edge, se = verify(roster, opponent, a, b, seed, 20000, 1)
    audit, audit_se = verify(roster, opponent, a, b, seed, 80000, 2)
    return dict(edge=edge, se=se, audit=audit, audit_se=audit_se)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    tasks = [(args.folder, p, y, n) for n in (20000, 5000) for p in ("espn", "yahoo")
             for y in range(2022, 2026)]
    with ProcessPoolExecutor(4) as pool:
        for task, panel in zip(tasks, pool.map(partial(replay.run, verification=check), tasks)):
            _, p, y, n = task
            panel.assign(draws=n).to_csv(args.output / f"verify-{p}-{y}-{n}.csv", index=False)
    panels = [pd.read_csv(args.output / f"verify-{p}-{y}-{n}.csv") for _, p, y, n in tasks]
    pd.concat(panels).to_csv(args.output / "lineup_verification.csv.gz", index=False, float_format="%.10f",
                             compression={"method": "gzip", "mtime": 0})
