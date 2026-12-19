"""Validate all four paths per draft and print aggregate championship comparisons."""
import argparse
from pathlib import Path

import pandas as pd

from grade_rival_queues import DRAFTS, FIELDS, YEARS, lr

KEY = ["profile", "season", "seed", "seat", "limit", "arm"]


def validate(df):
    expected = {(p, y, y * 1000 + i, i % fmt.n_teams, limit, arm)
                for p, fmt in lr.FORMATS.items() for y in YEARS for i in DRAFTS
                for limit in (1, 3) for arm in ("engine", "volume")}
    if len(df) != len(expected) or set(df[KEY].itertuples(index=False, name=None)) != expected:
        raise ValueError("Missing, duplicate or unmatched draft paths")
    counts = df[list(FIELDS)]
    if (df.isna().any().any() or (counts < 0).any().any() or (counts % 1 != 0).any().any()
            or (df.title > df.made).any() or (df.made > 1).any() or not df.wins.between(0, 14).all()
            or (df.submitted != df.won + df.lost + df.illegal).any()
            or (df.lost > df.contested).any() or (df.contested > df.submitted).any()
            or (df.rival_repeat > df.rival_multi).any() or (df.rival_multi > df.rival_windows).any()
            or (df.rival_wins > df.rival_requests).any()
            or (df.rival_requests > df.limit * df.rival_windows).any()
            or ((df.limit == 1) & (df.rival_multi > 0)).any()):
        raise ValueError("Inconsistent season or clearance counts")


def report(df):
    validate(df)
    print("|Format|Rival cap|Year|Drafts|Titles E/V|Gain/loss|Net|Playoffs E/V|Wins E/V|Points E/V|")
    print("|---|---:|---|---:|---|---|---:|---|---|---|")
    groups = [*df.groupby("profile"), ("both", df)]
    for profile, group in groups:
        for limit, runs in group.groupby("limit"):
            for y, rows in [*runs.groupby("season"), ("all", runs)]:
                a, b = [rows[rows.arm == k].set_index(["profile", "seed"]).sort_index()
                        for k in ("engine", "volume")]
                d = a.title - b.title
                print(f"|{profile}|{limit}|{y}|{len(a)}|{a.title.sum()}/{b.title.sum()}|"
                      f"{(d > 0).sum()}/{(d < 0).sum()}|{d.sum():+}|{a.made.sum()}/{b.made.sum()}|"
                      f"{a.wins.mean():.2f}/{b.wins.mean():.2f}|{a.points.mean():.1f}/{b.points.mean():.1f}|")
    print("\n|Format|Net at 1|Net at 3|Change|Net at 3 omitting 2022 / 23 / 24 / 25|")
    print("|---|---:|---:|---:|---|")
    for profile, rows in groups:
        totals = rows.groupby(["season", "limit", "arm"]).title.sum().unstack()
        net = (totals.engine - totals.volume).unstack()
        one, three = net[1].sum(), net[3].sum()
        omitted = " / ".join(f"{three - x:+}" for x in net[3])
        print(f"|{profile}|{one:+}|{three:+}|{three-one:+}|{omitted}|")
    print("\n|Format|Cap|Policy|Weeks|Filed|Contested|Won|Lost|Invalid|Rival weeks|Multi|Filed|Won|Repeat|")
    print("|---|---:|---|" + "---:|" * 11)
    for keys, rows in df.groupby(["profile", "limit", "arm"]):
        print("|" + "|".join(map(str, [*keys, *rows[list(FIELDS[2:])].sum()])) + "|")


def observed():
    """Wednesday holdings in the capped archive. Keep all identifiers internal."""
    from streamer.config import get_config
    from streamer.roster import waiver_log as wl

    for profile in lr.FORMATS:
        cfg = get_config(profile)
        wire, odds, events = (wl.read(cfg, f) for f in (wl.WIRE, wl.ODDS, wl.EVENTS))
        d = wl.windows(wire, odds, events)
        if d.empty:
            print(profile, "unavailable")
            continue
        morning = d[(d.season == 2026) & d.week.between(8, 15) & (d.horizon == "morning")]
        keys = ["season", "league", "observed_at", "player_id"]
        owners = wire.rename(columns={"synced_at": "observed_at"})[keys + ["slot"]]
        matched = morning[morning.state == "rival"].merge(owners, on=keys, validate="1:1")
        sizes = matched.groupby(["league", "week", "slot"]).size()
        print(profile, morning.week.nunique(), morning.state.value_counts().to_dict(),
              "rival team-weeks with 1+ and 2+", len(sizes), (sizes > 1).sum(),
              "confirmed rival waiver adds", int(morning.rival_waiver.sum()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--observed", action="store_true")
    args = parser.parse_args()
    files = sorted(args.path.glob("*.csv")) if args.path.is_dir() else [args.path]
    frame = pd.concat(map(pd.read_csv, files), ignore_index=True).sort_values(KEY)
    report(frame)
    if args.save:
        frame.to_csv(args.save, index=False)
    if args.observed:
        observed()
