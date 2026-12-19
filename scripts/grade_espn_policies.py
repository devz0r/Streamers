"""Run the predeclared idle fallback and drop guard on fresh ESPN seeds."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from grade_pickup_replay import YEARS, budgets, cr, inputs, lr, nflverse, season
from grade_rival_queues import volume_requests
from score_pickup_replay import decision
from trace_espn import ROOT


def idle(snap, report, selected):
    if selected:
        return selected
    for add, cut in volume_requests(snap, None, None):
        if not cr.sanity.move_problems(snap, add, cut):
            return [(add, cut)]
    return []


def guard(snap, report, selected):
    return [(add, cut) for add, cut in selected if lr._value(add) >= lr._value(cut)]


POLICIES = {"engine": None, "volume": None, "idle": idle, "guard": guard}
FRESH = range(901, 913)


def run(job):
    folder, dest, year, start = job
    data = inputs(folder, "espn", year)
    cr.lineup.use_profile(data.cfg)
    observed = budgets(pd.read_csv(ROOT / "reports/pickup_history.csv"), "espn")
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in range(start, start + 3):
            seed, mine = year * 1000 + i, i % lr.ESPN.n_teams
            first = cr.initial(data.rows[1], lr.ESPN, seed, mine)
            rows = [season(data, first, seed, mine, None, arm, observed, review=review)
                    for arm, review in POLICIES.items()]
            pd.DataFrame(rows).drop(columns="limit").to_csv(dest / f"{seed}.csv", index=False)
            print(seed, flush=True)


def report(d):
    expected = {(y, 1000*y+i, i % lr.ESPN.n_teams, a) for y in YEARS for i in FRESH for a in POLICIES}
    keys = ["season", "seed", "seat", "arm"]
    if (len(d) != len(expected) or set(d[keys].itertuples(index=False, name=None)) != expected
            or not d.profile.eq("espn").all() or d.isna().any().any()
            or not d.title.isin([0, 1]).all() or not d.made.isin([0, 1]).all()
            or (d.title > d.made).any() or (d.submitted != d.won + d.lost + d.illegal).any()):
        raise ValueError("Incomplete or inconsistent fresh panel")
    print("|Year|Policy|Drafts|Titles|Gain/loss vs engine|Net|Playoffs|Wins|Points|Filed|Won|")
    print("|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|")
    tests = []
    for year, df in [*d.groupby("season"), ("all", d)]:
        paired = df.pivot(index=["season", "seed"], columns="arm", values="title")
        for arm in POLICIES:
            a = df[df.arm == arm]
            diff = paired[arm] - paired.engine
            print(f"|{year}|{arm}|{len(a)}|{a.title.sum()}|{(diff > 0).sum()}/{(diff < 0).sum()}|"
                  f"{diff.sum():+}|{a.made.sum()}|{a.wins.mean():.2f}|{a.points.mean():.1f}|"
                  f"{a.submitted.sum()}|{a.won.sum()}|")
            if year == "all" and POLICIES[arm]:
                omitted, p, passed = decision(diff)
                values = " / ".join(f"{x:+}" for x in omitted)
                tests.append(f"|{arm}|{values}|{p:.5f}|{'pass' if passed else 'defer'}|")
    print("\n|Policy|Net omitting 2022 / 23 / 24 / 25|Paired p|Decision|")
    print("|---|---|---:|---|")
    print(*tests, sep="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.inputs:
        args.path.mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(4) as executor:
            list(executor.map(run, [(args.inputs, args.path, y, i) for i in FRESH[::3] for y in YEARS]))
    files = sorted(args.path.glob("*.csv")) if args.path.is_dir() else [args.path]
    frame = pd.concat(map(pd.read_csv, files), ignore_index=True).sort_values(["seed", "arm"])
    report(frame)
    if args.save:
        frame.to_csv(args.save, index=False)
