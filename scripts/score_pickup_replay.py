"""Audit the measured-volume draft panel and reproduce paired outcome tables."""
import argparse
from pathlib import Path

import pandas as pd
from scipy.stats import binomtest

from grade_pickup_replay import DRAFTS, YEARS, budgets, lr
from grade_rival_queues import FIELDS

KEY = ["profile", "season", "seed", "seat", "arm"]
COUNTS = [*FIELDS, "desired", "participating", "multiple", "rival_active"]


def validate(d):
    expected = {(p, y, y * 1000 + i, i % fmt.n_teams, arm)
                for p, fmt in lr.FORMATS.items() for y in YEARS for i in DRAFTS
                for arm in ("engine", "volume")}
    if len(d) != len(expected) or set(d[KEY].itertuples(index=False, name=None)) != expected:
        raise ValueError("Incomplete or duplicate paired drafts")
    counts = d[COUNTS]
    if (d.isna().any().any() or (counts < 0).any().any() or (counts % 1 != 0).any().any()
            or not d.wins.between(0, 14).all() or (d.title > d.made).any() or (d.made > 1).any()
            or (d.submitted != d.won + d.lost + d.illegal).any()
            or (d.lost > d.contested).any() or (d.contested > d.submitted).any()
            or (d.rival_requests > 3 * d.desired).any() or (d.rival_wins > d.rival_requests).any()
            or (d.rival_wins > d.desired).any() or (d.rival_active > d.participating).any()
            or (d.rival_repeat > d.multiple).any() or (d.participating > d.rival_windows).any()
            or (d.multiple > d.participating).any() or (d.rival_repeat > d.rival_active).any()
            or (d.rival_active + d.rival_repeat > d.rival_wins).any()
            or (d.participating + d.multiple > d.desired).any()):
        raise ValueError("Inconsistent outcomes or pickups")


def decision(delta):
    gains, losses = int((delta > 0).sum()), int((delta < 0).sum())
    p = binomtest(gains, gains + losses).pvalue if gains + losses else 1.
    yearly = delta.groupby(level="season").sum()
    omitted = yearly.sum() - yearly
    passed = (yearly.sum() > 0 and (yearly > 0).sum() >= 2 and (yearly < 0).sum() <= 1
              and omitted.min() > 0 and p < .025)
    return omitted, p, bool(passed)


def report(df, history):
    validate(df)
    print("|Format|Year|Drafts|Titles E/V|Gains/losses|Net|Playoffs E/V|Wins E/V|Points E/V|")
    print("|---|---|---:|---|---|---:|---|---|---|")
    tests = []
    for profile, group in [*df.groupby("profile"), ("both", df)]:
        for year, rows in [*group.groupby("season"), ("all", group)]:
            a, b = [rows[rows.arm == arm].set_index(KEY[:-1]).sort_index() for arm in ("engine", "volume")]
            d = a.title - b.title
            print(f"|{profile}|{year}|{len(d)}|{a.title.sum()}/{b.title.sum()}|"
                  f"{(d > 0).sum()}/{(d < 0).sum()}|{d.sum():+}|{a.made.sum()}/{b.made.sum()}|"
                  f"{a.wins.mean():.2f}/{b.wins.mean():.2f}|{a.points.mean():.1f}/{b.points.mean():.1f}|")
            if year == "all" and profile != "both":
                omitted, p, passed = decision(d)
                values = " / ".join(f"{x:+}" for x in omitted)
                tests.append(f"|{profile}|{values}|{p:.5f}|{'pass' if passed else 'defer'}|")
    print("\n|Format|Net omitting 2022 / 23 / 24 / 25|Paired p|Decision|")
    print("|---|---|---:|---|")
    print(*tests, sep="\n")
    print("\n|Format|Source|Team-weeks|Pickups|Per week|Any|Two or more|")
    print("|---|---|---:|---:|---:|---:|---:|")
    for profile, group in df.groupby("profile"):
        sizes = [n for week in budgets(history, profile) for n in week]
        def rates(label, weeks, adds, active, repeat):
            print(f"|{profile}|{label}|{weeks}|{adds}|{adds/weeks:.3f}|{active/weeks:.1%}|{repeat/weeks:.1%}|")
        rates("observed", len(sizes), sum(sizes), sum(n > 0 for n in sizes), sum(n > 1 for n in sizes))
        for arm, rows in group.groupby("arm"):
            t = rows[COUNTS].sum()
            rates(arm + " target", t.rival_windows, t.desired, t.participating, t.multiple)
            rates(arm + " realized", t.rival_windows, t.rival_wins, t.rival_active, t.rival_repeat)
    print("\n|Format|Policy|Filed|Won|Lost|Invalid|Won share|")
    print("|---|---|---:|---:|---:|---:|---:|")
    for (profile, arm), rows in df.groupby(["profile", "arm"]):
        t = rows[COUNTS].sum()
        print(f"|{profile}|{arm}|{t.submitted}|{t.won}|{t.lost}|{t.illegal}|{t.won/t.submitted:.1%}|")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("history", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    files = sorted(args.path.glob("*.csv")) if args.path.is_dir() else [args.path]
    frame = pd.concat(map(pd.read_csv, files), ignore_index=True).sort_values(KEY)
    report(frame, pd.read_csv(args.history))
    if args.save:
        frame.to_csv(args.save, index=False)
