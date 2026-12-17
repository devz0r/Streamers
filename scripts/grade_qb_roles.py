"""Forward test quarterback roles using trusted local replay caches and public outcomes."""

import argparse
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from streamer.config import get_config
from streamer.roster import lineup, projections, ros_backtest
from streamer.roster.vegas import BACKUP_QB_SHARE
from streamer.scoring import STAT_COLUMNS, rescore
from streamer.teams import normalize_team

FEATURES = ["top", "forecast", "gap", "last", "recent", "experience"]
KEY = ["week", "team", "pid"]


def replay(cfg, cache, seed):
    from grade_league_odds import weekly_projections

    weeks = weekly_projections(cfg, str(cache))
    if seed.exists():
        initial = pickle.loads(seed.read_bytes())
    else:
        history = projections._read_history(cfg, [2019, 2020, 2021], 2021)
        if set(history.season) != {2019, 2020, 2021}:
            raise ValueError("Incomplete seed history")
        roster = ros_backtest.rosters(cfg, 2021)
        injuries = ros_backtest.injuries(cfg, 2021)
        initial = {}
        for w in range(5, 18):
            status = ros_backtest.statuses(roster, injuries, w)
            initial[2021, w] = ros_backtest.project(history, cfg, 2021, w, status, lines=True)
        seed.write_bytes(pickle.dumps(initial))
    weeks.update(initial)
    for year in range(2021, 2026):
        yield year, pd.DataFrame([
            dict(week=w, pid=p.player_id, team=normalize_team(p.team), forecast=p.projection)
            for w in range(5, 18) for p in weeks[year, w]
            if p.position == "QB" and not p.status and (p.projection or 0) >= 3
        ])


def games(raw, year):
    s = pd.read_parquet(raw / "schedules.parquet")
    s = s.loc[(s.season == year) & (s.game_type == "REG") & s.result.notna()]
    kickoff = pd.to_datetime(s.gameday + " " + s.gametime).dt.tz_localize("America/New_York")
    return pd.concat([pd.DataFrame(dict(
        week=s.week, team=s[side + "_team"].map(normalize_team),
        starter=s[side + "_qb_id"], kickoff=kickoff))
        for side in ("home", "away")], ignore_index=True).sort_values("week")


def archive(cfg):
    columns = ["season", "week", "position", "status", "team", "nfl_id", "logged_at",
               "projection", "blended_projection", "vegas_points"]
    a = pd.read_parquet(cfg.results_dir / "skill_log.parquet", columns=columns)
    a = a.loc[(a.season == 2026) & a.week.between(9, 14)].copy()
    a["team"] = a.team.map(normalize_team)
    a = a.merge(games(cfg.raw_dir, 2026), on=["week", "team"], validate="m:1")
    a = a.loc[pd.to_datetime(a.logged_at, utc=True) < a.kickoff].copy()
    # Archived teammate rows can be asynchronous. Use only earlier or same-time evidence.
    a["first_price"] = pd.to_datetime(a.logged_at, utc=True).where(a.vegas_points.notna())
    a["priced"] = pd.to_datetime(a.logged_at, utc=True).ge(
        a.groupby(["week", "team"]).first_price.transform("min"))
    a = a.loc[(a.position == "QB")
              & (a.status == "") & (a.projection >= 3) & a.blended_projection.notna()
              & a.nfl_id.notna()].copy()
    return a.drop(columns=["starter", "kickoff"]).rename(
        columns={"nfl_id": "pid", "projection": "forecast", "blended_projection": "logged"})


def features(players, schedule):
    """Only previous team games may supply starters. Rank before matching labels."""
    rows = []
    for (week, team), group in players.groupby(["week", "team"]):
        if not ((schedule.week == week) & (schedule.team == team)).any():
            continue
        past = schedule.loc[schedule.week < week]
        starts = past.loc[past.team == team, "starter"].tail(4).tolist()
        group = group.sort_values(["forecast", "pid"], ascending=[False, True])
        for p in group.to_dict("records"):
            available = group
            if "logged_at" in p:
                available = group.loc[group.logged_at <= p["logged_at"]]
            pid = p["pid"]
            rivals = available.loc[available.pid != pid, "forecast"]
            rival = rivals.iloc[0] if len(rivals) else 0.
            rows.append(dict(p, top=int(available.pid.iloc[0] == pid), gap=p["forecast"] - rival,
                             last=int(bool(starts) and starts[-1] == pid),
                             recent=starts.count(pid), experience=int((past.starter == pid).sum())))
    return pd.DataFrame(rows)


def outcomes(cfg, year, players):
    raw = cfg.raw_dir
    schedule = games(raw, year)
    x = features(players, schedule).merge(schedule, on=["week", "team"], validate="m:1")
    roster = pd.read_parquet(raw / f"rosters_weekly_{year}.parquet",
                             columns=["week", "team", "gsis_id", "pfr_id"])
    roster["team"] = roster.team.map(normalize_team)
    roster = roster.rename(columns={"gsis_id": "pid"}).dropna().drop_duplicates()
    snaps = pd.read_parquet(raw / f"snap_counts_{year}.parquet")
    snaps = snaps.loc[snaps.game_type == "REG"].copy()
    snaps["team"] = snaps.team.map(normalize_team)
    snaps = snaps.rename(columns={"pfr_player_id": "pfr_id"})
    coverage = snaps.groupby(["week", "team"]).offense_snaps.max().rename("coverage")
    stats = pd.read_parquet(raw / f"player_stats_{year}.parquet")
    stats = stats.loc[stats.season_type == "REG"].copy()
    stats["team"] = stats.team.map(normalize_team)
    stats["points"] = rescore(stats, cfg._profile.get("offense_scoring"),
                              "fantasy_points_ppr", STAT_COLUMNS)
    stats = stats.rename(columns={"player_id": "pid"})
    x = x.merge(roster, how="left", on=KEY, validate="1:1")
    x = x.join(coverage, on=["week", "team"])
    ids = ["week", "team", "pfr_id"]
    x = x.merge(snaps.dropna(subset=ids)[ids + ["offense_snaps"]], on=ids, how="left", validate="m:1")
    x = x.merge(stats[KEY + ["points"]], on=KEY, how="left", validate="1:1")
    x = x.join(stats.groupby(["week", "team"]).size().rename("lines"), on=["week", "team"])
    x["season"] = year
    return label(x)


def label(x):
    start = x.pid == x.starter
    appeared = x.offense_snaps.fillna(0) > 0
    valid = (x.pfr_id.notna() & x.starter.notna() & (x.coverage > 0) & (x.lines > 0)
             & (~start | appeared) & (appeared | x.points.fillna(0).eq(0)))
    out = x.assign(role=np.select([start, appeared], [0, 1], default=2),
                   actual=x.points.fillna(0), valid=valid)
    return out


def predict(data, year):
    train = data.loc[data.valid & (data.season < year) & (data.season <= 2025)]
    test = data.loc[data.valid & (data.season == year)].copy()
    model = make_pipeline(StandardScaler(), LogisticRegression(C=1., max_iter=1000))
    model.fit(train[FEATURES], train.role)
    rates = pd.crosstab(train.top, train.role) + 1
    baseline = rates.div(rates.sum(axis=1), axis=0).loc[test.top].to_numpy()
    proposed = model.predict_proba(test[FEATURES])
    for name, probs in [("rank", baseline), ("model", proposed)]:
        test[name + "_loss"] = -np.log(probs[np.arange(len(test)), test.role].clip(1e-9))
        test[name + "_brier"] = ((probs - np.eye(3)[test.role]) ** 2).sum(axis=1)
    test[["start", "other", "zero"]] = proposed
    test["discount"] = test.forecast * np.where(test.top, 1., BACKUP_QB_SHARE)
    test["estimate"] = test.start * test.forecast + test.other * train.loc[train.role == 1, "actual"].mean()
    if year == 2026:
        # Sensitivity only. We lack the depth and news exemptions.
        cut = test.vegas_points.isna() & test.priced
        test["discount"] = test.forecast * np.where(cut, BACKUP_QB_SHARE, 1.)
    return test


def report(data):
    results = pd.concat([predict(data, y) for y in sorted(set(data.season) - {2021})])
    print("\nYear | Excluded | Starts / other / zero | Loss rank / model | Brier rank / model | "
          "RMSE raw / discount / model | MAE raw / discount / model | Logged RMSE / MAE")
    print("---|" * 7 + "---")
    history = results.loc[results.season < 2026]
    for key, g in [*history.groupby("season"), ("Pooled", history),
                   ("First", history.loc[history.top == 1]), ("Lower", history.loc[history.top == 0]),
                   ("Archive", results.loc[results.season == 2026]),
                   ("Archive without prop", results.loc[(results.season == 2026) & results.vegas_points.isna() & results.priced.eq(True)])]:
        if g.empty:
            continue
        def fmt(values):
            return " / ".join(f"{v:.4f}" for v in values)
        errors = g[["forecast", "discount", "estimate", "logged"]].sub(g.actual, axis=0)
        rmse = np.sqrt((errors ** 2).mean())
        mae = errors.abs().mean()
        excluded = (~data.loc[data.season.isin(g.season.unique()), "valid"]).sum()
        counts = " / ".join(map(str, np.bincount(g.role, minlength=3)))
        print(key, excluded if key not in ("First", "Lower", "Archive without prop") else "—",
              counts, fmt(g[["rank_loss", "model_loss"]].mean()),
              fmt(g[["rank_brier", "model_brier"]].mean()), fmt(rmse.iloc[:3]), fmt(mae.iloc[:3]),
              fmt([rmse.logged, mae.logged]) if g.logged.notna().any() else "—", sep=" | ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=["espn", "yahoo"])
    parser.add_argument("cache", type=Path)
    parser.add_argument("seed", type=Path)
    args = parser.parse_args()
    config = get_config().for_profile(args.profile)
    lineup.use_profile(config)
    frames = [outcomes(config, y, pool) for y, pool in replay(config, args.cache, args.seed)]
    frames.append(outcomes(config, 2026, archive(config)))
    print("####", args.profile.upper())
    report(pd.concat(frames, ignore_index=True))
