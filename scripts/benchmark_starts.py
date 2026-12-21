"""Offline wrapper around the same grading code used at publication."""

import argparse
from pathlib import Path

import pandas as pd

from streamer.config import get_config
from streamer.roster.start_benchmark import WEEK, load, reports, summarize


def refresh_public():
    """Refresh only public grading feeds for seasons represented in the archive."""
    import nflreadpy

    from streamer.data.cache import cached_frame
    from streamer.data.nflverse import load_schedules

    cfg = get_config("espn")
    load_schedules(cfg, refresh=True)
    years = set()
    for profile in ("espn", "yahoo"):
        path = get_config(profile).results_dir / "start_rates.parquet"
        years.update(pd.read_parquet(path, columns=["season"]).season.tolist())
    for year in sorted(years):
        for name in ("player_stats", "rosters_weekly", "snap_counts"):
            loader = getattr(nflreadpy, "load_" + name)
            cached_frame(
                cfg.raw_dir / f"{name}_{year}.parquet",
                lambda fn=loader, y=year: fn(seasons=[y]).to_pandas(),
                refresh=True,
                allow_stale_on_error=False,
            )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument(
        "--consensus", action="store_true", help="include runner-only expert comparisons"
    )
    p.add_argument(
        "--refresh-public", action="store_true", help="refresh nflverse grading inputs first"
    )
    args = p.parse_args()
    if args.refresh_public:
        refresh_public()
    now = pd.Timestamp.now(tz="UTC")
    d = pd.concat([load(get_config(profile), now, args.consensus) for profile in ("espn", "yahoo")])
    coverage, scores = reports(d)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, df in [("coverage", coverage), ("pairs", scores), ("summary", summarize(scores))]:
        df.to_csv(args.output / f"{name}.csv", index=False, float_format="%.6f")
    if coverage.empty:
        print("No eligible pregame observations")
        return
    print(coverage.groupby("platform").sum(numeric_only=True).drop(columns=WEEK).to_string())


if __name__ == "__main__":
    main()
