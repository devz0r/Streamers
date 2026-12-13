"""Bad weather and skill players, by kind of weather, on ten seasons of recorded weather.

    python scripts/grade_weather_bins.py

"Weather and skill players: tested, no" used four seasons of archived forecasts:
about 37 rain games and one wind threshold, too few to see heavy wind or a real
downpour. This uses what was recorded at every outdoor (or open-roof) regular-
season game, 2016-2025: nflverse's kickoff wind and temperature, and the
play-by-play's weather line ("Rain Temp: 45 F, Humidity: 90%, Wind: SW 22 mph")
for rain and snow, and for the wind where the schedule has none. Each game is
put in bins: wind 15-19 mph, wind 20+ mph, rain, snow, below freezing.

Two questions, per position, for players averaging 6+ over their last five games:

1. Does the weather move points at all? Points less his trailing five-game
   average, by bin, against calm dry games (mean and standard error).
2. Does it add anything once the betting line is known? The closing line
   already prices the forecast; the projections lean on the line. Points less
   his trailing average are predicted from his team's implied total, then from
   the implied total plus the bins; fitted on nine seasons, scored on the
   tenth (mean absolute error), for every season in turn.

Also each team's passes and runs in each bin against calm dry games, which is
the "bad weather means more running" story itself. Aggregates only; local data.
DECISIONS.md, "Weather and skill players, by kind of weather".
"""

from __future__ import annotations

import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
warnings.filterwarnings("ignore")

SEASONS = tuple(range(2016, 2026))
POS = ("QB", "RB", "WR", "TE")
BINS = ("wind_15", "wind_20", "rain", "snow", "freezing")
RAIN = re.compile(r"\b(rain|showers?|drizzle|thunderstorms?|storms?)\b", re.I)
SNOW = re.compile(r"\b(snow\w*|flurr\w*|sleet|wintry)\b", re.I)
HEDGE = re.compile(r"\b(chance|possible|likely|scattered|no rain|clearing|cleared|ending|after)\b", re.I)
WIND = re.compile(r"wind:?\s*(?:[nsew]{1,3}\s*)?(\d{1,2})\s*mph", re.I)


def game_weather(raw: Path) -> pd.DataFrame:
    """One row per game: rain, snow (from the play-by-play's weather line), wind and temperature."""
    rows = []
    for s in range(SEASONS[0], SEASONS[-1] + 1):
        p = pd.read_parquet(raw / f"pbp_{s}.parquet", columns=["game_id", "weather"])
        p = p.dropna(subset=["weather"]).drop_duplicates("game_id")
        for r in p.itertuples(index=False):
            text = str(r.weather)
            head = text.split("Temp")[0]                      # the conditions, before the numbers
            m = WIND.search(text)
            rows.append({"game_id": r.game_id,
                         "rain_txt": bool(RAIN.search(head)) and not HEDGE.search(head),
                         "snow_txt": bool(SNOW.search(head)) and not HEDGE.search(head),
                         "wind_txt": float(m.group(1)) if m else np.nan})
    return pd.DataFrame(rows)


def panel() -> pd.DataFrame:
    raw = ROOT / "data" / "raw"
    stats = []
    for s in range(SEASONS[0] - 1, SEASONS[-1] + 1):
        d = pd.read_parquet(raw / f"player_stats_{s}.parquet")
        stats.append(d[(d["season_type"] == "REG") & d["position"].isin(POS)][
            ["player_id", "season", "week", "position", "team", "fantasy_points_ppr"]])
    st = pd.concat(stats, ignore_index=True).sort_values(["player_id", "season", "week"])
    st["trail"] = st.groupby("player_id")["fantasy_points_ppr"].transform(lambda x: x.shift(1).rolling(5, min_periods=4).mean())
    sc = pd.read_parquet(raw / "schedules.parquet")
    sc = sc[(sc["game_type"] == "REG") & sc["season"].isin(SEASONS)]
    sc = sc.merge(game_weather(raw), on="game_id", how="left")
    rows = []
    for r in sc.itertuples():
        out = r.roof in ("outdoors", "open")
        wind = r.wind if pd.notna(r.wind) else r.wind_txt
        flags = {"wind_10": out and pd.notna(wind) and 10 <= wind < 15,
                 "wind_15": out and pd.notna(wind) and 15 <= wind < 20, "wind_20": out and pd.notna(wind) and wind >= 20,
                 "rain": out and bool(r.rain_txt is True), "snow": out and bool(r.snow_txt is True),
                 "freezing": out and pd.notna(r.temp) and r.temp < 32}
        for team, imp in ((r.home_team, (r.total_line + r.spread_line) / 2),
                          (r.away_team, (r.total_line - r.spread_line) / 2)):
            rows.append({"season": r.season, "week": r.week, "team": team, "game_id": r.game_id,
                         "implied": imp, "outdoor": out, **{k: float(v) for k, v in flags.items()}})
    tg = pd.DataFrame(rows)
    d = st.merge(tg, on=["season", "week", "team"], how="inner")
    d = d[d["trail"].notna() & (d["trail"] >= 6.0)].copy()
    d["f_imp"] = d["implied"] - d.groupby("season")["implied"].transform("mean")
    d["resid"] = d["fantasy_points_ppr"] - d["trail"]
    d["calm_dry"] = d["outdoor"] & (d[list(BINS)].sum(axis=1) == 0)
    return d, tg


def fit(train: pd.DataFrame, cols: list[str]) -> np.ndarray:
    X = np.column_stack([np.ones(len(train))] + [train[c].to_numpy(float) for c in cols])
    return np.linalg.solve(X.T @ X + 20.0 * np.diag([0.0] + [1.0] * len(cols)), X.T @ train["resid"].to_numpy(float))


def predict(b: np.ndarray, test: pd.DataFrame, cols: list[str]) -> np.ndarray:
    return b[0] + np.column_stack([test[c].to_numpy(float) for c in cols]) @ b[1:]


def team_plays(tg: pd.DataFrame) -> pd.DataFrame:
    """Each team-game's passes and runs (play-by-play), with its weather bins."""
    raw = ROOT / "data" / "raw"
    rows = []
    for s in SEASONS:
        p = pd.read_parquet(raw / f"pbp_{s}.parquet", columns=["game_id", "posteam", "play_type", "season_type"])
        p = p[(p["season_type"] == "REG") & p["play_type"].isin(["pass", "run"])]
        rows.append(p.groupby(["game_id", "posteam", "play_type"]).size().unstack(fill_value=0).reset_index())
    plays = pd.concat(rows, ignore_index=True).rename(columns={"posteam": "team"})
    return plays.merge(tg, on=["game_id", "team"], how="inner")


def main() -> int:
    d, tg = panel()
    out = d[d["outdoor"]]
    print(f"{d['game_id'].nunique()} games, {out['game_id'].nunique()} outdoors; player-games {len(d)}; "
          f"outdoor games in each bin: " + ", ".join(f"{b} {int(tg[tg[b] > 0]['game_id'].nunique())}" for b in BINS))
    print("\n1. Points above his trailing five-game average, against calm dry outdoor games (mean, standard error):")
    for pos in POS:
        x = out[out["position"] == pos]
        base = x[x["calm_dry"]]["resid"]
        bits = [f"calm dry {base.mean():+.2f} (n={len(base)})"]
        for b in BINS:
            y = x[x[b] > 0]["resid"]
            if len(y) >= 30:
                diff = y.mean() - base.mean()
                se = np.sqrt(y.var() / len(y) + base.var() / len(base))
                bits.append(f"{b} {diff:+.2f} +-{se:.2f} (n={len(y)})")
        print(f"  {pos}: " + "; ".join(bits))
    print("\n2. Beyond the betting line: mean absolute error, implied total -> implied total + weather bins, "
          "held out by season:")
    cols = list(BINS)
    for pos in POS:
        x = d[d["position"] == pos]
        per, tot = [], [0.0, 0.0, 0]
        for s in SEASONS:
            tr, te = x[x["season"] != s], x[x["season"] == s]
            e0 = te["resid"].to_numpy(float) - predict(fit(tr, ["f_imp"]), te, ["f_imp"])
            e1 = te["resid"].to_numpy(float) - predict(fit(tr, ["f_imp"] + cols), te, ["f_imp"] + cols)
            per.append((np.abs(e0).mean(), np.abs(e1).mean()))
            tot[0] += np.abs(e0).sum(); tot[1] += np.abs(e1).sum(); tot[2] += len(te)
        better = sum(b < a for a, b in per)
        coef = fit(x, ["f_imp"] + cols)
        eff = ", ".join(f"{c} {v:+.2f}" for c, v in zip(cols, coef[2:]))
        print(f"  {pos}: {tot[0] / tot[2]:.4f} -> {tot[1] / tot[2]:.4f}, better in {better} of {len(per)} seasons; "
              f"points beyond the line: {eff}")
    print("\n3. Team passes and runs a game, against calm dry outdoor games:")
    tp = team_plays(tg)
    o = tp[tp["outdoor"]]
    calm = o[o[list(BINS)].sum(axis=1) == 0]
    print(f"  calm dry: {calm['pass'].mean():.1f} passes, {calm['run'].mean():.1f} runs (n={len(calm)})")
    for b in BINS:
        y = o[o[b] > 0]
        if len(y) >= 30:
            print(f"  {b}: {y['pass'].mean() - calm['pass'].mean():+.1f} passes, "
                  f"{y['run'].mean() - calm['run'].mean():+.1f} runs (n={len(y)} team-games)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
