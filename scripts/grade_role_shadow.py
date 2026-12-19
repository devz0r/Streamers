"""Grade only frozen, timely role forecasts with completed public outcomes."""
import pandas as pd

from audit_weekly_projections import observations
from grade_injury_roles import metrics
from streamer.config import get_config
from streamer.roster import deadlines, injury_roles as roles


def timely(d, cfg):
    v = roles.VERSION
    if v not in d:
        return pd.DataFrame()
    d = d.dropna(subset=[v, v + "_position", v + "_at", "nfl_id"]).copy()
    d = d[((d.season > 2026) | ((d.season == 2026) & (d.week >= 16))) & (d.week <= 17)]
    d["logged_at"] = d[v + "_at"]
    return deadlines.eligible(d, cfg, deadlines.AUX)


def grade(cfg):
    data = deadlines.read(cfg.results_dir / "skill_log.parquet", cfg)
    data = timely(data, cfg)
    if data.empty:
        print(cfg.profile, "pending: no eligible shadow records")
        return
    print(cfg.profile, "frozen", len(data))
    s = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    for year, batch in data.groupby("season"):
        schedule = roles.schedule(cfg, year, 17)
        final = s[(s.season == year) & s.home_score.notna() & s.away_score.notna()]
        outcomes = []
        for gid in batch.game_id.unique():
            if gid not in set(final.game_id):
                continue
            try:
                outcomes.append(observations(cfg, year, schedule[schedule.game_id == gid]))
            except (FileNotFoundError, ValueError):
                continue
        if not outcomes:
            print(year, "pending outcomes")
            continue
        labels = pd.concat(outcomes)[roles.KEY + ["score"]]
        joined = batch.rename(columns={"nfl_id": "player"}).merge(labels, how="left", on=roles.KEY, validate="1:1")
        print(year, "ungraded", joined.score.isna().sum())
        for pos, group in joined.dropna(subset=["score"]).groupby("position"):
            for col in ("blended_projection", roles.VERSION + "_position", roles.VERSION):
                print(year, pos, col, metrics(group, group[col]))


if __name__ == "__main__":
    for name in ("espn", "yahoo"):
        grade(get_config(name))
