"""Validate complete conditional waiver pairs and print the frozen comparisons."""
import argparse
from pathlib import Path

import pandas as pd

from grade_espn_backups import BACKUP_FIELDS, FRESH, YEARS, lr
from grade_rival_queues import FIELDS
from score_pickup_replay import decision


def validate(d, drafts=FRESH):
    keys = ["season", "seed", "seat", "arm"]
    expected = {(y, y * 1000 + i, i % lr.ESPN.n_teams, arm)
                for y in YEARS for i in drafts for arm in ("engine", "backups")}
    if (len(d) != len(expected) or set(d[keys].itertuples(index=False, name=None)) != expected
            or not d.profile.eq("espn").all()):
        raise ValueError("Missing, duplicate or unmatched ESPN path")
    counts = d[[*FIELDS, *BACKUP_FIELDS]]
    if (d.isna().any().any() or (counts < 0).any().any() or (counts % 1 != 0).any().any()
            or not d.wins.between(0, 14).all() or (d.title > d.made).any() or (d.made > 1).any()
            or (d.submitted != d.won + d.lost + d.illegal).any()
            or (d.contested > d.submitted).any() or (d.lost > d.contested).any()
            or (d.loc[d.arm == "engine", list(BACKUP_FIELDS)] != 0).any().any()
            or (d.covered > d.submitted - d.attempts).any()
            or (d.planned < d.covered).any() or (d.planned > 2 * d.covered).any()
            or (d.activated > d.covered).any() or (d.activated > d.lost - d.backup_lost).any()
            or (d.attempts > d.planned).any() or (d.attempts < d.activated).any()
            or (d.attempts > 2 * d.activated).any()
            or (d.attempts != d.rescued + d.backup_lost + d.backup_illegal).any()
            or (d.backup_illegal > d.illegal).any() or (d.rescued > d.won).any()
            or (d.rescued > d.activated).any() or (d.second_wins > d.rescued).any()
            or (d.second_wins > d.attempts - d.activated).any()):
        raise ValueError("Inconsistent outcomes or conditional requests")
    # When no backup changes ownership, the paths must remain identical.
    base = d[d.arm == "engine"].set_index("seed")
    unchanged = d[(d.arm == "backups") & (d.rescued == 0)].set_index("seed")
    fields = ["title", "made", "wins", "points", "won", "windows", "rival_wins"]
    if not unchanged[fields].eq(base.loc[unchanged.index, fields]).all().all():
        raise ValueError("Paths diverged without a backup win")


def report(d):
    validate(d)
    print("|Season|Policy|Drafts|Titles|Playoffs|Mean wins|Mean points|Primary attempts|Primary wins|Total wins on wire|")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    groups = [*d.groupby("season"), ("all", d)]
    for year, rows in groups:
        for arm in ("engine", "backups"):
            a = rows[rows.arm == arm]
            print(f"|{year}|{arm}|{len(a)}|{a.title.sum()}|{a.made.sum()}|{a.wins.mean():.2f}|"
                  f"{a.points.mean():.1f}|{(a.submitted-a.attempts).sum()}|"
                  f"{(a.won-a.rescued).sum()}|{a.won.sum()}|")
    print("\n|Season|Gains/losses|Net titles|Covered|Planned|Activated|Attempts|Lost|Invalid|Won|Second wins|Drafts with wins|")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for year, rows in groups:
        a = rows[rows.arm == "backups"]
        totals = a[list(BACKUP_FIELDS)].sum()
        paired = rows.pivot(index=["season", "seed"], columns="arm", values="title")
        delta = paired.backups - paired.engine
        print(f"|{year}|{(delta > 0).sum()}/{(delta < 0).sum()}|{delta.sum():+}|"
              f"{totals.covered}|{totals.planned}|{totals.activated}|{totals.attempts}|"
              f"{totals.backup_lost}|{totals.backup_illegal}|{totals.rescued}|"
              f"{totals.second_wins}|{(a.rescued > 0).sum()}|")
        if year == "all":
            omitted, p, passed = decision(delta)
            values = " / ".join(f"{x:+}" for x in omitted)
            print(f"\nNet titles omitting 2022 / 23 / 24 / 25 were {values}. "
                  f"Paired p = {p:.5f}. Decision was {'pass' if passed else 'defer'}.")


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
