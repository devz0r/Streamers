"""Weather multipliers on the weekly number, fitted and held out on the walk-forward replay.

    python scripts/fit_weather_factors.py WEEKLY_CACHE [--forecast FORECASTS.parquet]

WEEKLY_CACHE: ``grade_league_odds.weekly_projections`` (2022-2025, our model's
own weekly number, built walk-forward with the closing lines). Each played
QB/RB/WR/TE week projected at 3+ is joined to its game's weather bins
(``grade_weather_bins``: wind 15-19 and 20+ mph, rain, snow, below freezing;
outdoor and open-roof games) and to what he scored. Per position and bin the
multiplier is (points / projection in that weather) over (points / projection
in calm dry outdoor games), shrunk toward 1 by ``K`` player-games; a game in
two bins takes both. Fitted on three seasons, scored on the fourth (RMSE on
every player-week and on the ones weather touched), against no weather.

By default the bins are the weather recorded at the game (an upper bound: it
cannot be known in advance). ``--forecast`` takes a table of game_id with the
forecast as issued (``wind``, ``precip`` mm over the kickoff window,
``temp``), built on the runner, and scores multipliers fitted on recorded
weather against bins read from the forecast: what production would see.
Prints aggregates and the multipliers fitted on all four seasons.
DECISIONS.md, "Weather in the weekly projection".
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
warnings.filterwarnings("ignore")

POS = ("QB", "RB", "WR", "TE")
SEASONS = (2022, 2023, 2024, 2025)
K = 150.0
#: A forecast reads as rain from this much precipitation (mm) over the game's hours.
RAIN_MM = 1.0


def bins_recorded() -> pd.DataFrame:
    """(season, week, team) -> bins, from recorded weather (grade_weather_bins)."""
    import grade_weather_bins as gwb

    gwb.SEASONS = SEASONS
    _d, tg = gwb.panel()
    return tg[["season", "week", "team", "game_id", "outdoor", *gwb.BINS, "wind_10"]]


def bins_forecast(tg: pd.DataFrame, fc: pd.DataFrame) -> pd.DataFrame:
    """The same bins, read from the forecast as issued (games with no forecast: no weather)."""
    import grade_weather_bins as gwb

    x = tg[["season", "week", "team", "game_id", "outdoor"]].merge(fc, on="game_id", how="left")
    out = x["outdoor"]
    w, p, t = x["wind"], x["precip"].fillna(0), x["temp"]
    x["wind_10"] = (out & w.between(10, 14.999)).astype(float)
    x["wind_15"] = (out & w.between(15, 19.999)).astype(float)
    x["wind_20"] = (out & (w >= 20)).astype(float)
    x["freezing"] = (out & (t < 32)).astype(float)
    x["snow"] = (out & (p >= RAIN_MM) & (t < 34)).astype(float)
    x["rain"] = (out & (p >= RAIN_MM) & ~(t < 34)).astype(float)
    return x[["season", "week", "team", "game_id", "outdoor", *gwb.BINS, "wind_10"]]


def panel(cache: Path) -> pd.DataFrame:
    from streamer.config import get_config
    from streamer.roster.projections import load_history

    weekly = pickle.loads(cache.read_bytes())
    rows = [(s, w, str(p.player_id), p.position, p.team, float(p.projection or 0.0))
            for (s, w), players in weekly.items() for p in players
            if p.position in POS and p.projection is not None and p.team]
    d = pd.DataFrame(rows, columns=["season", "week", "player_id", "position", "team", "proj"])
    d = d[d["proj"] >= 3.0]
    hist = load_history(get_config().for_profile("espn"))
    pts = hist.groupby(["player_id", "season", "week"])["fantasy_points_ppr"].sum().rename("pts").reset_index()
    return d.merge(pts, on=["player_id", "season", "week"], how="inner")      # played weeks only


POOLED = False
#: With ``--groups``: one multiplier per bin for backs, one for pass-catchers (QB/WR/TE).
GROUPS = None


def fit(d: pd.DataFrame, bins: list[str]) -> dict[str, dict[str, float]]:
    """Per position and bin; with ``POOLED``, one multiplier per bin for every
    position (each position's calm-dry ratio as its own base)."""
    if GROUPS:
        out = {}
        for members in GROUPS:
            sub = fit_pooled(d[d["position"].isin(members)], bins, members)
            for pos in members:
                out[pos] = dict(sub)
        return out
    if POOLED:
        return {pos: dict(fit_pooled(d, bins, POS)) for pos in POS}
    out = {}
    for pos in POS:
        x = d[d["position"] == pos]
        calm = x[x["outdoor"] & (x[bins].sum(axis=1) == 0)]
        base = calm["pts"].sum() / calm["proj"].sum()
        out[pos] = {}
        for b in bins:
            y = x[x[b] > 0]
            if len(y) == 0:
                out[pos][b] = 1.0
                continue
            raw = (y["pts"].sum() / y["proj"].sum()) / base
            out[pos][b] = float(1.0 + (raw - 1.0) * len(y) / (len(y) + K))
    return out


def fit_pooled(d: pd.DataFrame, bins: list[str], members) -> dict[str, float]:
    """One multiplier per bin across ``members`` (each position's calm-dry ratio as its own base)."""
    if True:
        num = {b: 0.0 for b in bins}
        den = {b: 0.0 for b in bins}
        n = {b: 0 for b in bins}
        for pos in members:
            x = d[d["position"] == pos]
            if x.empty:
                continue
            calm = x[x["outdoor"] & (x[bins].sum(axis=1) == 0)]
            base = calm["pts"].sum() / calm["proj"].sum()
            for b in bins:
                y = x[x[b] > 0]
                num[b] += y["pts"].sum()
                den[b] += y["proj"].sum() * base
                n[b] += len(y)
        return {b: (float(1.0 + (num[b] / den[b] - 1.0) * n[b] / (n[b] + K)) if den[b] else 1.0) for b in bins}


def _unused(d, bins):
    out = {}
    for pos in POS:
        x = d[d["position"] == pos]
        calm = x[x["outdoor"] & (x[bins].sum(axis=1) == 0)]
        base = calm["pts"].sum() / calm["proj"].sum()
        out[pos] = {}
        for b in bins:
            y = x[x[b] > 0]
            if len(y) == 0:
                out[pos][b] = 1.0
                continue
            raw = (y["pts"].sum() / y["proj"].sum()) / base
            out[pos][b] = float(1.0 + (raw - 1.0) * len(y) / (len(y) + K))
    return out


def apply(d: pd.DataFrame, m: dict, bins: list[str]) -> np.ndarray:
    f = np.ones(len(d))
    for pos, by in m.items():
        sel = (d["position"] == pos).to_numpy()
        for b, v in by.items():
            f[sel & (d[b].to_numpy() > 0)] *= v
    return d["proj"].to_numpy() * f


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cache")
    ap.add_argument("--forecast")
    ap.add_argument("--pooled", action="store_true", help="one multiplier per bin for every position, wind 15+ merged")
    ap.add_argument("--groups", action="store_true", help="with --pooled: backs and pass-catchers apart")
    ap.add_argument("--wind10", action="store_true", help="a 10-14 mph bin as well (DECISIONS.md, \"Moderate wind\")")
    a = ap.parse_args(argv)
    import grade_weather_bins as gwb

    global POOLED, GROUPS
    POOLED = a.pooled
    GROUPS = (("RB",), ("QB", "WR", "TE")) if a.groups else None
    bins = list(gwb.BINS) + (["wind_10"] if a.wind10 else [])
    base = panel(Path(a.cache))
    rec = bins_recorded()
    if a.pooled:
        rec["wind_15"] = ((rec["wind_15"] > 0) | (rec["wind_20"] > 0)).astype(float)
        rec["wind_20"] = 0.0
    d_rec = base.merge(rec, on=["season", "week", "team"], how="inner")
    d_test = d_rec
    label = "recorded weather"
    if a.forecast:
        fc = pd.read_parquet(a.forecast)
        fb = bins_forecast(rec, fc)
        if a.pooled:
            fb["wind_15"] = ((fb["wind_15"] > 0) | (fb["wind_20"] > 0)).astype(float)
            fb["wind_20"] = 0.0
        d_test = base.merge(fb, on=["season", "week", "team"], how="inner")
        label = f"forecast as issued ({fc['game_id'].nunique()} games with a forecast)"
    print(f"{len(d_rec)} played player-weeks projected at 3+; scored on {label}")
    for b in bins:
        print(f"  {b}: {int((d_test[b] > 0).sum())} player-weeks")
    rows = []
    for s in SEASONS:
        m = fit(d_rec[d_rec["season"] != s], bins)
        te = d_test[d_test["season"] == s]
        hit = (te[bins].sum(axis=1) > 0).to_numpy()
        e0 = te["pts"].to_numpy() - te["proj"].to_numpy()
        e1 = te["pts"].to_numpy() - apply(te, m, bins)
        rows.append((s, np.sqrt(np.mean(e0 ** 2)), np.sqrt(np.mean(e1 ** 2)),
                     np.sqrt(np.mean(e0[hit] ** 2)) if hit.any() else np.nan,
                     np.sqrt(np.mean(e1[hit] ** 2)) if hit.any() else np.nan, int(hit.sum())))
    r = pd.DataFrame(rows, columns=["season", "all0", "all1", "wx0", "wx1", "n_wx"])
    print(r.round(4).to_string(index=False))
    print(f"all player-weeks: better in {int((r.all1 < r.all0).sum())} of 4; in weather: better in "
          f"{int((r.wx1 < r.wx0).sum())} of 4 (RMSE {r.wx0.mean():.3f} -> {r.wx1.mean():.3f})")
    for pos in POS:
        x = d_test[d_test["position"] == pos]
        per = []
        for s in SEASONS:
            m = fit(d_rec[d_rec["season"] != s], bins)
            te = x[x["season"] == s]
            hit = (te[bins].sum(axis=1) > 0).to_numpy()
            if hit.sum() < 10:
                continue
            e0 = (te["pts"] - te["proj"]).to_numpy()[hit]
            e1 = (te["pts"].to_numpy() - apply(te, m, bins))[hit]
            per.append((np.sqrt(np.mean(e0 ** 2)), np.sqrt(np.mean(e1 ** 2))))
        if per:
            print(f"  {pos} in weather: better in {sum(b < a for a, b in per)} of {len(per)} seasons "
                  f"({np.mean([a for a, _ in per]):.3f} -> {np.mean([b for _, b in per]):.3f})")
    print("multipliers fitted on all four seasons (recorded weather):")
    print(json.dumps({p: {b: round(v, 3) for b, v in by.items()} for p, by in fit(d_rec, bins).items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
