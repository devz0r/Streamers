"""Use trusted championship_inputs caches only. No private pick output."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import csv
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from grade_championship import YEARS, inputs, nflverse
from streamer.roster import draft_replay as dr


def run(task):
    folder, boards, profile, year, repeats = task
    data = inputs(folder, profile, year)
    if boards:
        schedule = pd.read_parquet(data.cfg.raw_dir / "schedules.parquet")
        reg = schedule[(schedule.season == year) & (schedule.game_type == "REG")]
        opener = (
            pd.to_datetime(reg.gameday + " " + reg.gametime)
            .dt.tz_localize("America/New_York")
            .min()
        )
        with (boards / f"{profile}-{year}.csv").open() as f:
            players = dr.dated_board(csv.DictReader(f), profile, year, opener)
    else:
        players = data.rows[1]
    projected = {p.player_id for rows in data.rows.values() for p in rows}
    dr.cr.lineup.use_profile(data.cfg)
    out = []
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for rep in range(repeats):
            for seat in range(dr.lr.FORMATS[profile].n_teams):
                seed = year * 10000 + rep * 100 + seat
                results = {}
                for policy in dr.POLICIES:
                    state = dr.room(players, profile, seed, seat, policy)
                    key = tuple(tuple(p.player_id for p in t.roster) for t in state.teams)
                    depth = {
                        pos: sum(p.position == pos for p in state.teams[seat].roster)
                        for pos in dr.lr.NEEDS
                    }
                    unmatched = sum(pid not in projected for roster in key for pid in roster)
                    if policy == "base":
                        base = key
                    for waivers in (False, True):
                        if (key, waivers) not in results:
                            results[key, waivers] = dr.season_result(
                                deepcopy(state), data, seat, waivers
                            )
                        out.append(
                            dict(
                                source="dated" if boards else "week1_proxy",
                                profile=profile,
                                season=year,
                                seed=seed,
                                seat=seat + 1,
                                waivers=waivers,
                                policy=policy,
                                changed=key != base,
                                unmatched=unmatched,
                                **depth,
                                **results[key, waivers],
                            )
                        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--boards", type=Path)
    source.add_argument("--week1-proxy", action="store_true")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--profile", choices=list(dr.lr.FORMATS))
    parser.add_argument("--year", type=int, choices=YEARS)
    args = parser.parse_args()
    if args.repeats < 1 or args.output.exists():
        parser.error("Choose positive repeats and a fresh output folder")
    tasks = [
        (args.folder, args.boards, p, y, args.repeats)
        for p in dr.lr.FORMATS
        for y in YEARS
        if (not args.profile or p == args.profile) and (not args.year or y == args.year)
    ]
    with ProcessPoolExecutor(max_workers=4) as pool:
        df = pd.DataFrame([row for batch in pool.map(run, tasks) for row in batch])
    summary = dr.summarize(df)
    args.output.mkdir(parents=True)
    df.to_csv(args.output / "seats.csv", index=False)
    summary.to_csv(args.output / "summary.csv", index=False, float_format="%.3f")
