"""Reconstruct the recorded QB rule on each profile's last unlocked forecasts."""

import argparse
from pathlib import Path

import pandas as pd


def audit(rows):
    """Return coverage and mismatches without exposing player-level records."""
    known = rows.loc[rows.qb_discount_applied.notna()]
    bad = 0
    for r in known.itertuples():
        team = bool(r.team)
        cut = (team and not r.qb_has_prop and not r.status and r.qb_team_priced
               and r.qb_starter_call != "start" and r.qb_depth_order != 1 and r.qb_pre_discount > 0)
        expected = round(r.qb_pre_discount * r.qb_multiplier, 2) if cut else r.qb_pre_discount
        bad += int(cut != r.qb_discount_applied or (not cut and r.qb_multiplier != 1.)
                   or (team and r.qb_team_priced != (r.qb_has_prop or r.qb_teammate_priced))
                   or r.qb_has_prop != pd.notna(r.vegas_points)
                   or expected != r.blended_projection)
    return len(known), int(known.qb_discount_applied.sum()), bad


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("season", type=int)
    parser.add_argument("week", type=int)
    args = parser.parse_args()
    failed = False
    for profile in ("espn", "yahoo"):
        frame = pd.read_parquet(Path("results") / profile / "skill_log.parquet")
        rows = frame.loc[(frame.position == "QB") & (frame.season == args.season) & (frame.week == args.week)]
        if "qb_discount_applied" not in rows:
            print(profile, "No decision evidence")
            failed = True
            continue
        n, cuts, bad = audit(rows)
        print(f"{profile} recorded {n}/{len(rows)}, applied {cuts}, mismatches {bad}")
        failed |= not n or bool(bad)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
