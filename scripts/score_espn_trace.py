"""Reconcile same-board ESPN claim comparisons against the archived season paths."""
import argparse
from pathlib import Path

import pandas as pd

from trace_espn import ROOT


def report(d, panel):
    paths = panel[panel.profile == "espn"]
    engine = paths[paths.arm == "engine"].set_index("seed")
    flips = engine.title - paths[paths.arm == "volume"].set_index("seed").title
    keys = ["seed", "week", "policy", "request"]
    if d.duplicated(keys).any() or set(d.policy) != {"engine", "volume"}:
        raise ValueError("Duplicate or unknown path")
    windows = d.groupby(keys[:2]).policy.nunique()
    if not windows.eq(2).all():
        raise ValueError("Missing same-board comparison")
    e = d[d.policy == "engine"]
    for field, values in (("windows", e.groupby("seed").week.nunique()),
                          ("submitted", e.request.gt(0).groupby(e.seed).sum()),
                          ("won", e.groupby("seed").won.sum())):
        if not values.sort_index().eq(engine[field].sort_index()).all():
            raise ValueError(f"Mismatch in {field}")
    if set(e.seed) != set(engine.index):
        raise ValueError("Unmatched seeds")
    w = e.drop_duplicates(["seed", "week"])
    adds = d[d.request > 0].copy()
    adds["net"] = adds.added_points - adds.cut_points
    wins = adds[adds.won == 1]
    print("|Engine title outcome|Drafts|Weeks|No request|Priority crossings|Rule-only wins|While idle|Priority overlap|")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    groups = [("gain", flips == 1), ("loss", flips == -1), ("same", flips == 0), ("all", flips.notna())]
    missed = wins[(wins.policy == "volume") & (wins.unique_win == 1)]
    for label, mask in groups:
        seeds = flips.index[mask]
        a = w[w.seed.isin(seeds)]
        b = missed[missed.seed.isin(seeds)]
        print(f"|{label}|{len(seeds)}|{len(a)}|{a.engine_idle.sum()}|{a.budget_blocks.sum()}|"
              f"{len(b)}|{b.engine_idle.sum()}|{int(b.blocked.sum())}|")
    idle = missed[missed.engine_idle == 1]
    print(f"\nThe rule won at least one add in {idle.groupby(['seed', 'week']).ngroups} idle windows. "
          f"Of those adds, {(idle.net > 0).sum()} outscored the cut and {(idle.net == 0).sum()} tied.")
    print("\n|Group|Won|Mean add|Mean cut|Net|Cut outscored add|")
    print("|---|---:|---:|---:|---:|---:|")
    for name, group in wins.groupby("policy"):
        for label, x in [("all", group), ("exclusive", group[group.unique_win == 1]),
                         ("idle", group[group.engine_idle == 1]),
                         ("active", group[(group.engine_idle == 0) & (group.unique_win == 1)]),
                         ("same position", group[group.position == group.cut_position]),
                         ("different position", group[group.position != group.cut_position]),
                         ("title gains", group[group.seed.isin(flips.index[flips == 1])]),
                         ("title losses", group[group.seed.isin(flips.index[flips == -1])]),
                         ("negative projected upgrade", group[group.upgrade < 0]),
                         ("nonnegative projected upgrade", group[group.upgrade >= 0])]:
            if label == "all" or 0 < len(x) < len(group):
                if name == "engine" and label == "active":
                    continue
                print(f"|{name} {label}|{len(x)}|{x.added_points.mean():.2f}|{x.cut_points.mean():.2f}|"
                      f"{x.net.mean():+.2f}|{(x.net < 0).sum()}|")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    files = sorted(args.path.glob("*.csv")) if args.path.is_dir() else [args.path]
    frame = pd.concat(map(pd.read_csv, files), ignore_index=True).sort_values(["seed", "week", "policy", "request"])
    report(frame, pd.read_csv(ROOT / "reports/pickup_replay.csv"))
    if args.save:
        frame.to_csv(args.save, index=False)
