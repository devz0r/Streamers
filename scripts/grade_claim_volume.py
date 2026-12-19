"""Exploratory multi-request baseline. Reproduce all simpler controls before scoring."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from grade_championship import DRAFTS, YEARS, cr, inputs, lr, nflverse
from score_championship import KEY, validate


def requests(snap, cfg, seed):
    roster = snap.my_team.roster
    protect = lr.best_lineup(roster, snap.starting_slots)
    queue = []
    for p in sorted(snap.free_agents, key=lr._value, reverse=True):
        if p.is_long_term_out:
            continue
        drop = lr._droppable(roster, p, protect)
        if drop and lr._value(p) >= lr._value(drop) + lr.UPGRADE:
            queue.append((p, drop))
            protect.append(drop)
            if len(queue) == 3:
                break
    return queue


def run(task):
    folder, profile, year = task
    data = inputs(folder, profile, year)
    rows = []
    # Exercise the identical path, changing only the request picker. The
    # three original non-title strategies are negative controls.
    with (patch.object(nflverse, "games_frame", lambda cfg: data.games),
          patch.object(cr, "title_requests", requests),
          patch.object(cr, "offer", lambda *args: (False, None))):
        for i in DRAFTS:
            rows.extend(cr.replay(data, year * 1000 + i, i % lr.FORMATS[profile].n_teams))
    return pd.DataFrame(rows)


def collect(frame, ref):
    validate(frame)
    validate(ref)
    controls = ["coverage", "rule", "matchup"]
    def fixed(rows):
        return rows[rows.arm.isin(controls)].sort_values(KEY + ["arm"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(fixed(frame), fixed(ref), check_exact=True)
    return frame[frame.arm == "combined"].assign(arm="multiple").sort_values(KEY)


def report(rows, ref):
    validate(ref)
    expected = ref[ref.arm == "combined"].set_index(KEY)
    multiple = rows.set_index(KEY)
    if (not rows.arm.eq("multiple").all() or not multiple.index.is_unique
            or not multiple.index.sort_values().equals(expected.index.sort_values())):
        raise ValueError("Missing paired claim control")
    lines = ["| Profile | Year | N | Claims won | Wins | Playoffs | Titles | Combined titles | Gained | Lost | Δ wins |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p in lr.FORMATS:
        group = multiple.loc[p]
        for year in [*YEARS, "All"]:
            data = group if year == "All" else group.loc[[year]]
            paired = expected.loc[p].loc[data.index]
            diff = paired.title - data.title
            lines.append(f"| {p} | {year} | {len(data)} | {data.wins_on_wire.sum()} | {data.wins.mean():.3f} | "
                         f"{data.made.sum()} | {data.title.sum()} | {paired.title.sum()} | {(diff > 0).sum()} | "
                         f"{(diff < 0).sum()} | {(paired.wins - data.wins).mean():+.3f} |")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Input directory or precomputed control CSV")
    parser.add_argument("--reference", type=Path, default=Path("reports/championship_replay.csv"))
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    baseline = pd.read_csv(args.reference)
    if args.source.is_dir():
        jobs = [(args.source, p, y) for p in lr.FORMATS for y in YEARS]
        with ProcessPoolExecutor(4) as executor:
            results = collect(pd.concat(list(executor.map(run, jobs))), baseline)
    else:
        results = pd.read_csv(args.source)
    print(report(results, baseline))
    if args.csv:
        results.to_csv(args.csv, index=False)
