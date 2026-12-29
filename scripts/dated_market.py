"""Compare the undated Sleeper market with timestamped Underdog drafts. Aggregates only.

Reads a leading slice of each public pick file (drafts are stored in random id order, so the
slice samples the whole summer) and never loads user columns. Keep the files outside Git.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from market_replay import prices
from public_drafts import POSITIONS, load
from scipy.stats import spearmanr

from streamer.roster.players import normalize_name

BASE = "https://storage.googleapis.com/underdog-inc/underblog/"
FILES = {
    2022: "BBM_III_Dumps/BBM_III_Regular_Season_Dump_Part_00_01302023.csv",
    2023: "BBM_IV_Rosters/best_ball_mania_iv_2023_r1_results_pick_by_pick.csv",
    2024: "2025_Best_Ball_Mania_V/best_ball_mania_v_rd1.csv",
    2025: "2025_best_ball_mania_vi/best_ball_mania_vi_rd1.csv",
}
WINDOWS = {
    "may_june": ("05-01", "07-01"),
    "july": ("07-01", "08-01"),
    "early_august": ("08-01", "08-16"),
    "final": ("08-25", "09-04"),
}
COLUMNS = ["draft_id", "draft_time", "player_name", "position_name", "overall_pick_number"]
SKILL = ("QB", "RB", "WR", "TE")


def fetch(folder, megabytes):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    for year, name in FILES.items():
        target = folder / f"{year}.csv"
        if target.exists():
            continue
        head = {"Range": f"bytes=0-{megabytes * 1_000_000 - 1}"}
        with requests.get(BASE + name, headers=head, stream=True, timeout=120) as r:
            r.raise_for_status()
            with target.with_suffix(".tmp").open("wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        target.with_suffix(".tmp").replace(target)


def dated(path, year):
    """Average pick per window. The last line may be cut off, so drop it."""
    d = pd.read_csv(path, usecols=COLUMNS, on_bad_lines="skip", low_memory=False).iloc[:-1]
    d = d[d.position_name.isin(SKILL)]
    when = pd.to_datetime(d.draft_time, errors="coerce", format="mixed", utc=True)
    d["name"] = d.player_name.map(normalize_name)
    out, counts = {}, {}
    for key, (start, stop) in WINDOWS.items():
        w = d[(when >= f"{year}-{start}") & (when < f"{year}-{stop}")]
        g = w.groupby(["name", "position_name"]).overall_pick_number.agg(["mean", "size"])
        out[key] = g["mean"][g["size"] >= 5]
        counts[key] = w.draft_id.nunique()
    return out, counts


def sleeper(rooms, year):
    out = {}
    for key, keep in (("sleeper_ppr", lambda r: r.points == 1), ("sleeper_all", lambda r: True)):
        picked = [r for r in rooms if r.year == year and keep(r)]
        for r in picked:
            r.reference = True
        names = {s: (n, POSITIONS[p]) for r in picked for s, n, p in zip(r.ids, r.names, r.picks)}
        adp = prices(picked, year, []).mean(axis=1)
        series = pd.Series({names[s]: v for s, v in adp.items()})
        out[key] = series[~series.index.duplicated()]
    return out


def panel(folder, rooms, raw):
    frames, counts = [], {}
    for year in FILES:
        markets, counts[year] = dated(folder / f"{year}.csv", year)
        d = pd.DataFrame({**markets, **sleeper(rooms, year)}).dropna()
        d.index.names = ["name", "position"]
        stats = pd.read_parquet(raw / f"player_stats_{year}.parquet")
        stats = stats[stats.season_type.eq("REG") & stats.week.between(1, 17)]
        stats["name"] = stats.player_display_name.map(normalize_name)
        points = stats.groupby(["name", "position"]).fantasy_points_ppr.sum()
        d["points"] = points.reindex(d.index).fillna(0)
        frames.append(d[d.final <= 150].assign(year=year).reset_index())
    return pd.concat(frames, ignore_index=True), counts


def skill(d):
    """Rank correlation of price with season points inside each year and position."""
    groups = [g for _, g in d.groupby(["year", "position"])]
    size = [len(g) for g in groups]
    return {
        c: np.average([spearmanr(-g[c], g.points)[0] for g in groups], weights=size)
        for c in (*WINDOWS, "sleeper_ppr", "sleeper_all")
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("public", "dated", "raw", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--megabytes", type=int, default=150)
    a = parser.parse_args()
    fetch(a.dated, a.megabytes)
    d, counts = panel(a.dated, load(a.public)[0], a.raw)
    rows = [dict(year=y, players=len(g), **skill(g)) for y, g in [*d.groupby("year"), ("all", d)]]
    rng = np.random.default_rng(0)
    draws = pd.DataFrame(
        skill(d.groupby(["year", "position"]).sample(frac=1, replace=True, random_state=rng))
        for _ in range(400)
    )
    table = pd.DataFrame(rows)
    for low, label in ((2.5, "low"), (97.5, "high")):
        gap = draws.sub(draws.final, axis=0)
        table.loc[len(table)] = dict(
            year=f"minus_final_{label}",
            players=len(d),
            **{c: np.percentile(gap[c], low) for c in gap},
        )
    for y, n in counts.items():
        table.loc[len(table)] = dict(year=f"drafts_{y}", players=0, **n)
    table.to_csv(a.output, index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
