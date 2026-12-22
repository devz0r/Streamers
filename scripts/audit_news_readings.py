"""Paired pregame diagnostic for the archived weekly participation calls.

For weeks logged before answers were timed and fingerprinted (through week
15, and the start of 16): only the latest shared read per player survives, and
a timestamp identifies a shared run, not necessarily identical text or a fresh
response. Later weeks: ``grade_news_llm.py``. No API calls.
"""

import argparse

import pandas as pd

from streamer.config import get_config
from streamer.roster.deadlines import calendar, utc
from streamer.teams import normalize_team


def paired(readings, games, roster, snaps, profile, week):
    d = readings[readings.week.eq(week)].dropna(subset=["model"]).copy()
    if d.empty:
        return pd.DataFrame()
    d["team"] = d.team.map(normalize_team)
    d["time"] = pd.to_datetime(d.logged_at.map(utc), utc=True)
    d["kick"] = pd.to_datetime([(games.get((week, t)) or (None,))[0] for t in d.team], utc=True)
    models = sorted(d.model.unique())
    d = d[d.time < d.kick]
    key = ["team", "player_id", "time"]
    panel = d.pivot(index=key, columns="model", values="llm_plays").reindex(columns=models).dropna()
    panel = panel.reset_index().sort_values("time").drop_duplicates("player_id", keep="last")
    if panel.empty:
        return pd.DataFrame()

    def slate(feed):
        frame = feed[feed.week.eq(week)].copy()
        frame["team"] = frame.team.map(normalize_team)
        return frame

    ids = slate(roster).rename(columns={profile + "_id": "player_id"}).dropna(subset=["player_id"])
    ids = ids[~ids.duplicated("player_id", keep=False)]
    ids = ids[ids.pfr_id.isna() | ~ids.duplicated(["team", "pfr_id"], keep=False)]
    times = (
        slate(snaps).dropna(subset=["pfr_player_id"]).rename(columns={"pfr_player_id": "pfr_id"})
    )
    columns = ["offense_snaps", "defense_snaps", "st_snaps"]
    times = times.dropna(subset=columns)
    times["played"] = times[columns].sum(axis=1) > 0
    # Require completed games and participation evidence for the team.
    complete = {team for (w, team), game in games.items() if w == week and game and game[3]}
    covered = complete & set(times.loc[times.played, "team"])
    panel = panel[panel.team.isin(covered)].merge(
        ids[["team", "player_id", "pfr_id", "status"]], on=["team", "player_id"], validate="1:1"
    )
    panel = panel.merge(
        times[["team", "pfr_id", "played"]], on=["team", "pfr_id"], how="left", validate="m:1"
    )
    panel = panel[panel.played.notna() | panel.status.isin(["RES", "INA"])]
    if panel.empty:
        return pd.DataFrame()
    actual = panel.played.eq(True)
    results = []
    for model in models:
        call = panel[model].isin(["yes", "likely"])
        results.append(
            dict(
                reader=model,
                cases=len(panel),
                played=int(actual.sum()),
                correct=int((call == actual).sum()),
                false_play=int((call & ~actual).sum()),
                missed_play=int((~call & actual).sum()),
                unknown=int(panel[model].eq("unknown").sum()),
            )
        )
    return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("season", type=int)
    parser.add_argument("week", type=int)
    args = parser.parse_args()
    for profile in ("espn", "yahoo"):
        cfg = get_config(profile)
        games, _ = calendar(cfg, args.season)

        def feed(name, cfg=cfg):
            return pd.read_parquet(cfg.raw_dir / f"{name}_{args.season}.parquet")

        logs = pd.read_parquet(
            cfg.results_dir / "news_llm_log.parquet",
            columns=["season", "week", "team", "player_id", "logged_at", "model", "llm_plays"],
        )
        result = paired(
            logs[logs.season.eq(args.season)],
            games,
            feed("rosters_weekly"),
            feed("snap_counts"),
            profile,
            args.week,
        )
        print(
            profile, "no matched evidence" if result.empty else "\n" + result.to_string(index=False)
        )


if __name__ == "__main__":
    main()
