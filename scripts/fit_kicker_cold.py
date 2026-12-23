"""Does a kicker score less than projected outdoors in the cold?

    python scripts/championship_inputs.py WORK units
    python scripts/fit_kicker_cold.py WORK [forecasts.csv]

Our misses: the walk-forward kicker replay for 2022-2025 and this season's
frozen pregame forecasts. Earlier seasons (2015-2021) have no replay, so their
misses are kicking points against the implied total and the roof. The points
off per 10F under 50 (20F at the most) are fitted on the seasons before each
one scored. ``forecasts.csv`` (game_id, temp: scripts/fetch_weather_forecasts.py)
scores 2022-2025 on the forecast in place of the recorded temperature.
Recorded temperatures train. DECISIONS.md, "Kickers in the cold".
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from streamer.config import get_config  # noqa: E402
from streamer.data.nflverse import _nflreadpy, load_schedules, team_games  # noqa: E402

CONF = {"below": 50, "per_10": 1.0, "most": 2.0}         # one point per 10F: the fit scales it
SHRINK = 50.0                                            # games' worth of "no effect"


def early(cfg, games) -> pd.DataFrame:
    """2015-2021: kicking points less what the implied total and roof expect."""
    parts = []
    for year in range(2015, 2022):
        p = pd.read_parquet(cfg.raw_dir / f"pbp_{year}.parquet", columns=[
            "game_id", "posteam", "field_goal_result", "field_goal_attempt", "kick_distance", "extra_point_result",
            "extra_point_attempt"])
        p = p[(p.field_goal_attempt == 1) | (p.extra_point_attempt == 1)]
        fg = np.where(p.field_goal_result.eq("made"),
                      np.select([p.kick_distance >= 50, p.kick_distance >= 40], [5, 4], 3), -1)
        p["act"] = np.where(p.field_goal_attempt == 1, fg, p.extra_point_result.eq("good"))
        parts.append(p.groupby(["game_id", "posteam"]).act.sum())
    kicks = pd.concat(parts)
    x = games[games.season.between(2015, 2021) & games.team_score.notna()].copy()
    x["act"] = [kicks.get((g, t), 0) for g, t in zip(x.game_id, x.team)]
    a = np.c_[np.ones(len(x)), x.team_implied_total, x.is_dome]
    return x.assign(miss=x.act - a @ np.linalg.lstsq(a, x.act, rcond=None)[0])


def slope(d: pd.DataFrame) -> float:
    from streamer.kicker_cold import points

    d = d[d.is_dome.eq(0) & d.temp.notna()]
    z = points(d.temp, CONF)
    return float(-(z * (d.miss - d.miss[z == 0].mean())).sum() / ((z ** 2).sum() + SHRINK))


def main(work: str, forecasts: str | None = None) -> int:
    from streamer.kicker_cold import points

    base = get_config()
    games = team_games(load_schedules(base))
    games = games[games.game_type.eq("REG")]
    # This season's schedule has no temperatures: play-by-play carries them in words.
    p = _nflreadpy().load_pbp(seasons=[base.current_season]).to_pandas().drop_duplicates("game_id")
    said = p.set_index("game_id").weather.astype(str).str.extract(r"Temp:\s*(-?\d+)")[0].astype(float)
    games["temp"] = games.temp.fillna(games.game_id.map(said))
    old = early(base, games)
    ahead = pd.read_csv(forecasts).set_index("game_id").temp if forecasts else None
    for profile in base.profile_names:
        cfg = base.for_profile(profile)
        u = pd.read_parquet(Path(work) / f"{profile}-units.parquet").rename(columns={"fantasy_points": "actual_points"})
        h = pd.read_parquet(cfg.results_dir / "history.parquet")
        h = h[h.season.eq(base.current_season) & h.starter_status.eq("matched")]
        cols = ["season", "week", "team", "expected_points", "actual_points"]
        d = pd.concat([x.loc[x.position.eq("K"), cols] for x in (u, h)]).dropna().merge(
            games[["season", "week", "team", "game_id", "is_dome", "roof", "temp"]], on=["season", "week", "team"])
        d["miss"] = d.actual_points - d.expected_points
        print(profile)
        for year in sorted(d.season.unique()):
            k = slope(pd.concat([old, d[d.season < year]]))
            t = d[d.season.eq(year)]
            temp = t.game_id.map(ahead) if ahead is not None and year < base.current_season else t.temp
            off = k * points(temp.where(t.is_dome.eq(0)), CONF)
            new = t.miss + off
            print(f"  {year}: {k:.2f} a 10F, {int((off > 0).sum())} cold of {len(t)}; squared error "
                  f"{(t.miss ** 2).mean():.3f} -> {(new ** 2).mean():.3f}, absolute {t.miss.abs().mean():.3f} -> "
                  f"{new.abs().mean():.3f}")
        print(f"  all seasons: {slope(pd.concat([old, d])):.2f} a 10F")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
