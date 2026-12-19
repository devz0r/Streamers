"""Reconcile three ESPN policy paths and report paired title and usage comparisons."""
import argparse
from pathlib import Path

import pandas as pd

from grade_lineup_backups import COUNTS, FRESH
from score_espn_backups import validate as validate_pairs
from score_pickup_replay import decision

ARMS = ("engine", "backups", "screen")


def validate(d, drafts=FRESH):
    if set(d.arm) != set(ARMS):
        raise ValueError("Unexpected policy")
    for arm in ARMS[1:]:
        pair = d[d.arm.isin(["engine", arm])].copy()
        pair.loc[pair.arm == arm, "arm"] = "backups"
        validate_pairs(pair, drafts=drafts)
    counts = d[[*COUNTS, "ever_started", "starts", "paired"]]
    s = d[d.arm == "screen"]
    if ((counts < 0).any().any() or (counts % 1 != 0).any().any()
            or (d.ever_started > d.rescued).any() or (d.ever_started > d.starts).any()
            or (d.paired > d.starts).any() or ((d.ever_started == 0) & (d.starts > 0)).any()
            or ((d.paired == 0) & (d.points_over_bench != 0)).any()
            or (d.loc[d.arm != "screen", list(COUNTS)] != 0).any().any()
            or (s.considered != s.planned + s.rejected_gain + s.rejected_priority + s.rejected_depth).any()):
        raise ValueError("Inconsistent screening or usage counts")


def report(d):
    validate(d)
    groups = [*d.groupby("season"), ("all", d)]
    print("|Year|Policy|Drafts|Titles|Playoffs|Mean wins|Mean points|Primary wins|Backup wins|")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for year, rows in groups:
        for arm in ARMS:
            a = rows[rows.arm == arm]
            print(f"|{year}|{arm}|{len(a)}|{a.title.sum()}|{a.made.sum()}|{a.wins.mean():.2f}|"
                  f"{a.points.mean():.2f}|{(a.won-a.rescued).sum()}|{a.rescued.sum()}|")
    print("\n|Screen vs|2022|2023|2024|2025|Net|Gains/losses|Net omitting 2022 / 23 / 24 / 25|Paired p|Decision|")
    print("|---|---:|---:|---:|---:|---:|---|---|---:|---|")
    titles = d.pivot(index=["season", "seed"], columns="arm", values="title")
    for arm in ARMS[:2]:
        diff = titles.screen - titles[arm]
        omitted, p, passed = decision(diff)
        yearly = "|".join(f"{x:+}" for x in diff.groupby(level="season").sum())
        values = " / ".join(f"{x:+}" for x in omitted)
        print(f"|{arm}|{yearly}|{diff.sum():+}|{(diff>0).sum()}/{(diff<0).sum()}|{values}|"
              f"{p:.5f}|{'pass' if passed else 'defer'}|")
    print("\n|Year|Policy|Planned|Activated|Attempts|Won|Ever started|Starts|Paired|Mean edge|")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for year, rows in groups:
        for arm in ARMS[1:]:
            a = rows[rows.arm == arm].sum(numeric_only=True)
            edge = f"{a.points_over_bench/a.paired:+.2f}" if a.paired else "N/A"
            cols = ["planned", "activated", "attempts", "rescued", "ever_started", "starts", "paired"]
            print(f"|{year}|{arm}|" + "|".join(str(int(a[k])) for k in cols) + f"|{edge}|")
    print("\n|Year|Considered|Depth rejection|Gain rejection|Priority rejection|Kept|")
    print("|---|---:|---:|---:|---:|---:|")
    for year, rows in groups:
        totals = rows[rows.arm == "screen"][[*COUNTS, "planned"]].sum()
        print(f"|{year}|" + "|".join(map(str, totals)) + "|")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    files = sorted(args.path.glob("*.csv")) if args.path.is_dir() else [args.path]
    frame = pd.concat(map(pd.read_csv, files), ignore_index=True).sort_values(["seed", "arm"])
    report(frame)
    if args.save:
        frame.to_csv(args.save, index=False)
