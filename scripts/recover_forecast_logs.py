"""Stage public, one-row-per-key logs from the last Git copies before kickoff.

Run from a full checkout. Outputs go to a new directory, never over live logs.
"""
import argparse
import io
from pathlib import Path
import subprocess

import pandas as pd

from streamer.config import get_config
from streamer.roster import deadlines as d
from streamer.teams import normalize_team

BASE = "2009758f"


def git(*args):
    return subprocess.check_output(["git", *args])


def read(ref, path):
    return pd.read_parquet(io.BytesIO(git("show", f"{ref}:{path}")))


def recover(cfg, name, key, output):
    path = f"results/{cfg.profile}/{name}_log.parquet"
    base = read(BASE, path)
    assert base.season.eq(2026).all() and not base.duplicated(key).any()
    games, weeks = d.calendar(cfg, 2026)
    if not games:
        raise ValueError("Missing 2026 schedule")
    if name == "odds":
        cuts = base.week.map({w: v[0] for w, v in weeks.items()})
    else:
        cuts = pd.Series([g[0] if (g := games.get((r.week, normalize_team(r.team)))) else pd.NaT
                          for r in base.itertuples()], index=base.index)
    log = git("log", "--first-parent", "--format=%ct %H", BASE, "--", path).decode().splitlines()
    commits = sorted((pd.Timestamp(int(t), unit="s", tz="UTC"), sha)
                     for t, sha in (line.split() for line in log))
    copies = []
    for cut, group in base.groupby(cuts):
        before = [(t, sha) for t, sha in commits if t < cut]
        if not before:
            continue
        t, sha = before[-1]
        cols = key + (["team"] if name == "skill" else [])
        old = read(sha, path).merge(group[cols], on=cols, validate="1:1")
        old = old[old.logged_at.map(d.utc) <= t + pd.Timedelta(seconds=1)].copy()
        old["revision"] = sha
        old["deadline"] = cut.isoformat()
        if name == "skill":
            old["ros_logged_at"] = t.isoformat()
        copies.append(old)
    # A later logged pregame point estimate can exist even if its commit
    # landed after kickoff. Legacy season values had no independent timestamp.
    if name == "skill":
        base["ros_value"] = float("nan")
    both = pd.concat([*copies, base], ignore_index=True).drop_duplicates(key + ["logged_at"])
    if name == "odds":
        out = d.latest(both, both.week.map({w: v[0] for w, v in weeks.items()}), key)
    else:
        out = d.eligible(both, cfg, key)
    late = (base.logged_at.map(d.utc) >= cuts).sum()
    print(cfg.profile, name, "base", len(base), "unknown", cuts.isna().sum(), "late", late,
          "eligible", len(out), "recovered", len(out) - (cuts.notna().sum() - late),
          "Git verified", out.revision.notna().sum(), flush=True)
    out.sort_values(key).to_parquet(output / Path(path).name, index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    for profile in ("espn", "yahoo"):
        folder = args.output / profile
        folder.mkdir(parents=True)
        for name, key in [("odds", ["season", "week", "team_id"]), ("unit", d.UNIT), ("skill", d.SKILL)]:
            recover(get_config().for_profile(profile), name, key, folder)
