"""Shadow-only injury replacement forecasts. No adjustment to player values."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from ..scoring import STAT_COLUMNS, rescore
from ..teams import normalize_team
from . import deadlines

POSITIONS = ("RB", "WR", "TE")
FEATURES = ("carries", "targets", "goal", "passing", "competition", "previous")
UNIT = ["team", "game", "position"]
KEY = ["team", "week", "player"]
MODEL = Path(__file__).with_name("injury_roles.json")
VERSION = "roles_v1"


def history(cfg, year, games):
    """Raw public activity by team game. Blank detail is distinct from zero."""
    root = cfg.raw_dir
    s = pd.read_parquet(root / f"player_stats_{year}.parquet")
    s = s[s.game_id.isin(games.game_id)].copy()
    s["team"] = s.team.map(normalize_team)
    s["points"] = rescore(s, cfg._profile.get("offense_scoring"), "fantasy_points_ppr", STAT_COLUMNS)
    s = s.rename(columns={"player_id": "player"})
    s = s[s.position.isin(POSITIONS)][KEY + ["position", "carries", "targets", "points"]]
    s = s.merge(games, on=["team", "week"], validate="m:1")
    pbp = root / f"pbp_{year}.parquet"
    if not pbp.exists():
        return s.assign(goal=np.nan, passing=np.nan)
    cols = ["game_id", "play_type", "yardline_100", "down", "rusher_player_id", "receiver_player_id"]
    p = pd.read_parquet(pbp, columns=cols)
    p = p[p.game_id.isin(games.game_id) & p.play_type.isin(["run", "pass"])].copy()
    p["player"] = p.rusher_player_id.where(p.play_type == "run", p.receiver_player_id)
    p["goal"] = p.yardline_100.le(5)
    p["passing"] = p.down.isin([3, 4]) & p.play_type.eq("pass")
    detail = p.groupby(["game_id", "player"])[["goal", "passing"]].sum().reset_index()
    s = s.merge(detail, on=["game_id", "player"], how="left", validate="m:1")
    for col, field in (("goal", "yardline_100"), ("passing", "down")):
        covered = s.game_id.isin(p.loc[p[field].notna(), "game_id"])
        s[col] = s[col].fillna(0).where(covered)
    return s


def cases(forecasts, stats, games):
    """One highest projected available replacement per team, week and position."""
    f = forecasts[forecasts.position.isin(POSITIONS)].merge(games, on=["team", "week"], validate="m:1")
    f = f.sort_values(["forecast", "player"], ascending=[False, True])
    out = f.status.isin(["OUT", "O", "IR", "IR-R", "INJURY_RESERVE"])
    lead = f[~out].drop_duplicates(UNIT)
    lead = lead[(lead.forecast >= 5) & (lead.game > 3) & (lead.player != "00-0033897")]
    prior = pd.concat([stats.assign(game=stats.game + k) for k in (1, 2, 3)], ignore_index=True)
    prior = prior.merge(f.loc[out, UNIT + ["player"]].assign(out=True), how="left",
                        on=UNIT + ["player"], validate="m:1")
    prior["work"] = prior.carries + prior.targets
    prior["out"] = prior.out.eq(True)
    heavy = prior.groupby(UNIT + ["player"]).work.transform("sum") >= np.where(prior.position == "RB", 24, 12)
    missing = prior[prior.out & heavy]
    on_team = prior[~prior.out]
    d = lead.merge(missing[UNIT].drop_duplicates(), on=UNIT, validate="1:1")
    unit = pd.MultiIndex.from_frame(d[UNIT])
    person = pd.MultiIndex.from_frame(d[UNIT + ["player"]])
    for col in FEATURES[:4]:
        def totals(frame, by, index):
            total = frame.groupby(by)[col].sum(min_count=1)
            return total.reindex(index, fill_value=0).to_numpy()
        vacated = totals(missing, UNIT, unit)
        available = totals(on_team, UNIT, unit)
        own = totals(on_team, UNIT + ["player"], person)
        d[col] = (vacated / 3) * (own + 1) / (available + 2)
        if col in ("goal", "passing"):
            incomplete = prior[prior[col].isna()].groupby(UNIT).size()
            d.loc[unit.isin(incomplete.index), col] = np.nan
    counts = on_team.groupby(UNIT).work.sum().reindex(unit, fill_value=0).to_numpy()
    own = on_team.groupby(UNIT + ["player"]).work.sum().reindex(person, fill_value=0).to_numpy()
    d["competition"] = (counts - own) / 3
    d = d.merge(stats[KEY + ["points"]], on=KEY, how="left", validate="1:1").sort_values("week")
    residual = d.points - d.forecast
    group = [d.team, d.player, d.position]
    earlier = residual.groupby(group).shift()
    d["previous"] = earlier.fillna(0).groupby(group).cumsum() / (3 + earlier.notna().groupby(group).cumsum())
    return d.drop(columns="points")


def predict(d, model):
    correction = np.full(len(d), model["intercept"])
    for col, (mean, scale, coef) in model["features"].items():
        correction += (d[col].fillna(mean).to_numpy() - mean) / scale * coef
    return np.maximum(0., d.forecast.to_numpy() + correction.clip(-3, 3))


def schedule(cfg, year, week):
    s = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    s = s[(s.season == year) & (s.game_type == "REG") & s.week.between(1, week)]
    games = pd.concat([s[["week", "game_id"]].assign(team=s[side].map(normalize_team))
                       for side in ("home_team", "away_team")]).sort_values("week")
    games["game"] = games.groupby("team").cumcount() + 1
    return games


def attach(rows, cfg, year, week):
    """Append shadow numbers only to pregame log rows. Never edit a snapshot."""
    if not rows or (year, week) < (2026, 16) or week > 17:
        return
    f = pd.DataFrame(rows)
    old = deadlines.read(cfg.results_dir / "skill_log.parquet", cfg)
    if not old.empty:
        f = pd.concat([old[(old.season == year) & (old.week < week)], f], ignore_index=True)
    f = f.dropna(subset=["nfl_id"]).drop_duplicates(["week", "nfl_id"], keep="last")
    f = f.rename(columns={"nfl_id": "player", "blended_projection": "forecast"})
    f["team"] = f.team.map(normalize_team)
    games = schedule(cfg, year, week)
    past = games[games.week < week]
    stats = history(cfg, year, past)
    required = past.sort_values("week").groupby("team").tail(3)
    covered = set(zip(stats.team, stats.week))
    ready = {t for t, g in required.groupby("team") if all((t, w) in covered for w in g.week)}
    d = cases(f[KEY + ["forecast", "status", "position"]], stats, games)
    models = json.loads(MODEL.read_text())[cfg.profile]
    eligible = d[(d.week == week) & d.team.isin(ready)]
    values = {}
    for pos, group in eligible.groupby("position"):
        predictions = predict(group, models[pos])
        control = predict(group, dict(intercept=models[pos]["intercept"], features={}))
        values.update(zip(group.player, zip(predictions, control)))
    stamp = pd.Timestamp.now(tz="UTC")
    for row in rows:
        if row["nfl_id"] in values and stamp < deadlines.utc(row["deadline"]):
            full, simple = values[row["nfl_id"]]
            row[VERSION] = round(float(full), 4)
            row[VERSION + "_position"] = round(float(simple), 4)
            row[VERSION + "_at"] = stamp.isoformat()
