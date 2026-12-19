"""Grade frozen marginal forecasts from Week 16 onward against public results."""
from pathlib import Path

import numpy as np
import pandas as pd

import audit_weekly_projections as weekly
import score_skill_tails as audit
from streamer.config import get_config
from streamer.roster import deadlines, injury_roles
from streamer.teams import normalize_team

PANEL = Path(__file__).resolve().parents[1] / "reports/skill_tails.csv.gz"
FIELDS = {"tail_v1_" + key: key for key in [*audit.TARGETS, "play"]}


def timely(cfg):
    d = deadlines.read(cfg.results_dir / "skill_log.parquet", cfg)
    if not set(FIELDS) <= set(d):
        return pd.DataFrame()
    d = d.dropna(subset=[*FIELDS, "nfl_id", "game_id", "deadline"]).copy()
    d = d[((d.season > 2026) | ((d.season == 2026) & (d.week >= 16))) & d.week.between(1, 17)]
    d = deadlines.eligible(d, cfg, deadlines.AUX)
    d = d.rename(columns={**FIELDS, "nfl_id": "player", "blended_projection": "forecast"})
    d["team"] = d.team.map(normalize_team)
    return d[(d.player != weekly.EXCLUDED) & d.position.isin(weekly.POSITIONS)
             & (d.forecast >= np.where(d.position == "QB", 12, 5))]


def resolved(cfg, year, batch):
    s = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    games = injury_roles.schedule(cfg, year, 17)
    final = s[(s.season == year) & s.home_score.notna() & s.away_score.notna()]
    labels = []
    for gid in set(batch.game_id) & set(final.game_id):
        try:
            labels.append(weekly.observations(cfg, year, games[games.game_id == gid]))
        except (FileNotFoundError, ValueError):
            continue  # incomplete feeds stay ungraded
    if not labels:
        return pd.DataFrame()
    keys = weekly.KEY + ["game_id"]
    obs = pd.concat(labels)[keys + ["score", "source"]]
    return batch.merge(obs, on=keys, validate="1:1").dropna(subset=["score"])


def grade(cfg):
    data = timely(cfg)
    if data.empty:
        print(cfg.profile, "pending, no eligible frozen ranges")
        return
    panel = pd.read_csv(PANEL)
    history = audit.prepare(panel[panel.year.between(2022, 2025)].dropna(subset=["score"]))
    offsets = audit.bust_offset(history)
    for year, batch in data.groupby("season"):
        scored = resolved(cfg, year, batch)
        print(cfg.profile, year, "frozen", len(batch), "ungraded", len(batch) - len(scored))
        if scored.empty:
            continue
        scored = audit.prepare(scored.assign(profile=cfg.profile))
        paired = scored.join(offsets, on=audit.KEY)
        for position, g in audit.by_position(paired):
            corrected = (g.bust + g.offset.fillna(0)).clip(0, 1)
            values = audit.summary(g)
            values["shadow_bust_loss"] = ((g.score.le(5) - corrected) ** 2).mean()
            print(position, {key: round(float(v), 6) for key, v in values.items()})


if __name__ == "__main__":
    for profile in ("espn", "yahoo"):
        grade(get_config(profile))
