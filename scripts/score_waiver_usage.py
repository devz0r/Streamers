"""Offline reconciliation and tables for optional ESPN waiver stints and priority."""
import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
KEY = ["seed", "arm"]
TARGET = KEY + ["week", "player"]


def read(folder, name):
    files = sorted(folder.glob(f"{name}-*.csv")) or [folder / f"espn_{name}.csv"]
    return pd.concat(map(pd.read_csv, files), ignore_index=True).sort_values(TARGET)


def validate(stints, requests, archive):
    expected = archive.set_index(KEY)
    for df in (stints, requests):
        if (df.duplicated(TARGET).any() or not df.week.between(2, 17).all() or df.isna().any().any()
                or not df.groupby(KEY).size().index.equals(expected.sort_index().index)):
            raise ValueError("Missing or duplicate trace")
    checks = [(stints, expected.won), (stints[stints.depth > 0], expected.rescued),
              (stints[stints.depth == 2], expected.second_wins),
              (requests, expected.submitted - expected.attempts)]
    for df, count in checks:
        if not df.groupby(KEY).size().reindex(expected.index, fill_value=0).eq(count).all():
            raise ValueError("Trace count differs from archived replay")
    primary = stints[stints.depth == 0]
    if (set(primary[TARGET].itertuples(index=False, name=None)) !=
            set(requests[requests.actual == 1][TARGET].itertuples(index=False, name=None))):
        raise ValueError("Primary wins differ from stints")
    if (not stints.depth.isin([0, 1, 2]).all() or not stints["last"].between(stints.week, 17).all()
            or (stints.games > stints["last"] - stints.week + 1).any()
            or ((stints.dropped > 0) & (stints.dropped != stints["last"] + 1)).any()):
        raise ValueError("Invalid stint")
    for key in ("saved", "free"):
        rank = requests[key + "_rank"]
        changed = requests[key] != requests.actual
        if (not rank.between(1, 10).all() or (rank > requests["rank"]).any()
                or (changed & (rank == requests["rank"])).any()
                or not requests[key].isin([0, 1]).all()):
            raise ValueError("Invalid restored priority")


def expand(stints):
    rows = []
    for r in stints.itertuples():
        seen = set()
        for w, points, bench, replacement in json.loads(r.starts):
            if (w in seen or not r.week <= w <= r.last or (bench is None) != (replacement is None)
                    or bench == r.player or len(seen) >= r.games):
                raise ValueError("Invalid start")
            seen.add(w)
            rows.append(dict(seed=r.seed, arm=r.arm, depth=r.depth, stint=r.Index, week=w,
                             points=points, delta=round(points-replacement, 6) if bench is not None else None))
    return pd.DataFrame(rows)


def report(stints, requests, archive):
    validate(stints, requests, archive)
    s = stints.reset_index(drop=True)
    starts = expand(s)
    print("|Year|Policy and claim|Wins|Ever started|Starts|Team games held|Unfilled|Paired|Above bench|Mean edge|")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    def usage(year, label, rows):
        selected = starts[starts.stint.isin(rows.index)]
        paired = selected.delta.dropna()
        edge = f"{paired.mean():+.2f}" if len(paired) else "N/A"
        print(f"|{year}|{label}|{len(rows)}|{selected.stint.nunique()}|{len(selected)}|{rows.games.sum()}|"
              f"{len(selected)-len(paired)}|{len(paired)}|{(paired > 0).sum()}|{edge}|")
    for year, group in [*s.groupby(s.seed // 1000), ("all", s)]:
        usage(year, "engine primary", group[group.arm == "engine"])
        usage(year, "backups primary", group[(group.arm == "backups") & (group.depth == 0)])
        usage(year, "backups alternate", group[group.depth > 0])
    usage("all", "first alternate", s[s.depth == 1])
    usage("all", "second alternate", s[s.depth == 2])
    print("\n|Claim|Period|Starts|Paired|Bench points|Starter points|Difference|")
    print("|---|---|---:|---:|---:|---:|---:|")
    for name, rows in [("engine primary", starts[starts.arm == "engine"]),
                       ("backups primary", starts[(starts.arm == "backups") & (starts.depth == 0)]),
                       ("backups alternate", starts[starts.depth > 0])]:
        for period, subset in [("regular", rows[rows.week <= 14]), ("playoffs", rows[rows.week > 14])]:
            paired = subset.dropna(subset=["delta"])
            points, edge = paired.points.sum(), paired.delta.sum()
            print(f"|{name}|{period}|{len(subset)}|{len(paired)}|{points-edge:.2f}|{points:.2f}|{edge:+.2f}|")
    print("\n|Policy|Regular starts|Playoff starts|Regular primary points|Regular backup points|Other points|Total points|")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for arm, group in starts.groupby("arm"):
        regular = group[group.week <= 14]
        primary = regular[regular.depth == 0].points.sum()
        backup = regular[regular.depth > 0].points.sum()
        total = archive[archive.arm == arm].points.sum()
        print(f"|{arm}|{len(regular)}|{len(group)-len(regular)}|{primary:.2f}|{backup:.2f}|"
              f"{total-primary-backup:.2f}|{total:.2f}|")
    print("\n|Year|Policy|Priority restored|Requests|Better rank|New wins|Displaced wins|Net|Drafts with new wins|")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for year, group in [*requests.groupby(requests.seed // 1000), ("all", requests)]:
        for arm, key in [("engine", "saved"), ("backups", "saved"), ("backups", "free")]:
            a = group[group.arm == arm]
            d = a[key] - a.actual
            better = a[key + "_rank"] < a["rank"]
            label = "last clearance" if key == "saved" else "backup only"
            print(f"|{year}|{arm}|{label}|{len(a)}|{better.sum()}|{(d > 0).sum()}|"
                  f"{(d < 0).sum()}|{d.sum():+}|{a[d > 0].seed.nunique()}|")


    print("\n|Policy|Priority restored|QB|RB|WR|TE|Distinct player-weeks|Mean projection|")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for arm, key in [("engine", "saved"), ("backups", "saved"), ("backups", "free")]:
        gained = requests[(requests.arm == arm) & (requests[key] > requests.actual)].copy()
        gained["season"] = gained.seed // 1000
        counts = "|".join(str((gained.position == pos).sum()) for pos in ("QB", "RB", "WR", "TE"))
        unique = len(gained.drop_duplicates(["season", "week", "player"]))
        avg = f"{gained.projection.mean():.2f}" if len(gained) else "N/A"
        label = "last clearance" if key == "saved" else "backup only"
        print(f"|{arm}|{label}|{counts}|{unique}|{avg}|")


    print("\n|Seed|Backup week|Claim week|Player key|Position|Projected|Rank before/after|Effect|")
    print("|---|---:|---:|---|---|---:|---|---|")
    changed = requests[(requests.arm == "backups") & (requests.free != requests.actual)]
    for r in changed.sort_values(TARGET).itertuples():
        effect = "recovered" if r.free else "displaced"
        print(f"|{r.seed}|{r.backup_week}|{r.week}|{r.player}|{r.position}|{r.projection:.2f}|"
              f"{r.rank}/{r.free_rank}|{effect}|")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    frames = {name: read(args.folder, name) for name in ("stints", "priority")}
    report(frames["stints"], frames["priority"], pd.read_csv(ROOT / "reports/espn_backups.csv"))
    if args.save:
        for name, df in frames.items():
            df.to_csv(args.save / f"espn_{name}.csv", index=False)
