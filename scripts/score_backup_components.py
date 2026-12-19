"""Score predeclared paired contrasts without treating repeated arms as new drafts."""
import argparse
from pathlib import Path

import pandas as pd
from scipy.stats import binomtest

from grade_backup_components import ARMS, CONTRASTS, FRESH, SWITCHES
from score_lineup_backups import validate as validate_panel


def validate(frame):
    if set(frame.arm) != set(ARMS):
        raise ValueError("Missing or unexpected arm")
    for name, (floor, price) in SWITCHES.items():
        panel = frame[frame.arm.isin(["engine", "backups", name])].copy()
        panel.loc[panel.arm == name, "arm"] = "screen"
        validate_panel(panel, drafts=FRESH)
        screen = panel[panel.arm == "screen"]
        if ((not floor and screen.rejected_gain.any())
                or (not price and screen.rejected_priority.any())):
            raise ValueError("Disabled component rejected alternatives")
    fields = ["title", "made", "wins", "points", "won", "starts", "ever_started", "points_over_bench"]
    if (frame.groupby(["seed", "acquisition_path"])[fields].nunique() > 1).any().any():
        raise ValueError("Same acquisitions gave different results")


def compare(delta):
    yearly = delta.groupby(level="season").sum()
    gains, losses = int((delta > 0).sum()), int((delta < 0).sum())
    p = binomtest(gains, gains + losses).pvalue if gains + losses else 1.
    omitted = yearly.sum() - yearly
    passed = (yearly.sum() > 0 and (yearly > 0).sum() >= 2 and (yearly < 0).sum() <= 1
              and omitted.min() > 0 and p < .0125)
    return yearly, omitted, gains, losses, p, bool(passed)


def report(frame):
    validate(frame)
    print("|Year|Policy|Drafts|Titles|Playoffs|Wins|Points|Primary wins|Backup wins|Ever started|Starts|Paired|Mean edge|")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for year, group in [*frame.groupby("season"), ("all", frame)]:
        for arm in ARMS:
            a = group[group.arm == arm]
            n = a.paired.sum()
            edge = f"{a.points_over_bench.sum()/n:+.2f}" if n else "N/A"
            print(f"|{year}|{arm}|{len(a)}|{a.title.sum()}|{a.made.sum()}|{a.wins.mean():.2f}|"
                  f"{a.points.mean():.2f}|{(a.won-a.rescued).sum()}|{a.rescued.sum()}|"
                  f"{a.ever_started.sum()}|{a.starts.sum()}|{n}|{edge}|")
    print("\n|Policy|Considered|Depth veto|Gain veto|Priority veto|Planned|Activated|Attempts|Backup wins|")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for arm in SWITCHES:
        keys = ["considered", "rejected_depth", "rejected_gain", "rejected_priority",
                "planned", "activated", "attempts", "rescued"]
        totals = frame.loc[frame.arm == arm, keys].sum()
        print(f"|{arm}|" + "|".join(map(str, totals)) + "|")
    paths = frame.pivot(index=["season", "seed"], columns="arm", values="acquisition_path")
    titles = frame.pivot(index=["season", "seed"], columns="arm", values="title")
    for label, contrasts in [("Component tests", CONTRASTS),
                             ("Descriptive controls", [(a,b) for a in SWITCHES for b in ARMS[:2]])]:
        print(f"\n#### {label}\n")
        print("|Candidate vs reference|Changed drafts|2022|2023|2024|2025|Net|Gains/losses|Net omitting 22 / 23 / 24 / 25|Paired p|Decision|")
        print("|---|---:|---:|---:|---:|---:|---:|---|---|---:|---|")
        for a, b in contrasts:
            changed = (paths[a] != paths[b]).sum()
            years, omitted, gains, losses, p, passed = compare(titles[a] - titles[b])
            result = ("pass" if passed else "defer") if (a, b) in CONTRASTS else "descriptive"
            annual = "|".join(f"{n:+}" for n in years)
            sensitivity = " / ".join(f"{n:+}" for n in omitted)
            print(f"|{a} vs {b}|{changed}|{annual}|{gains-losses:+}|{gains}/{losses}|"
                  f"{sensitivity}|{p:.5f}|{result}|")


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
