"""Expanding-season RB/WR projection study. Only aggregate results leave the cache."""

import argparse
from pathlib import Path

import draft_pick_replay as sim
import numpy as np
import pandas as pd
from public_drafts import load

GROUPS = {
    "age": ["age", "older"],
    "experience": ["experience", "second_year"],
    "usage": ["games", "carries", "targets", "per_game", "late"],
    "efficiency": ["rush_rate", "target_rate"],
    "capital": ["capital"],
    "trades": ["moved", "moved_points"],
    "vacated": ["vacated"],
    "injury": ["out", "reserve"],
}
BASE = ["prior", "rookie"]


def offseason(trades, year):
    dt = pd.to_datetime(trades.trade_date)
    return trades.loc[dt.between(f"{year}-01-15", f"{year}-07-31")].sort_values("trade_date")


def features(root, year, prior, draft, trades, ids):
    y = year - 1
    totals, players = prior
    r = pd.read_parquet(root / f"rosters_weekly_{y}.parquet")
    r = r[(r.season == y) & (r.game_type == "REG") & r.week.between(1, 17)].sort_values("week")
    last = r.drop_duplicates("gsis_id", keep="last").set_index("gsis_id")
    v = players[players.position.isin(["RB", "WR"])].set_index("gsis_id").join(totals, how="inner")
    v["team"] = last.team
    v["age"] = year - pd.to_datetime(last.birth_date, errors="coerce").dt.year
    v["experience"] = last.years_exp + 1
    v["rookie"] = 0
    v["capital"] = 0.0
    v["pfr"] = last.pfr_id
    s = pd.read_parquet(root / f"player_stats_{y}.parquet")
    s = s[(s.season == y) & (s.season_type == "REG") & s.week.between(1, 17)].copy()
    s["late"] = (s.targets + s.carries) * s.week.ge(13)
    usage = s.groupby("player_id")[
        ["carries", "targets", "rushing_yards", "receiving_yards", "late"]
    ].sum()
    usage["games"] = s.groupby("player_id").week.nunique()
    usage["per_game"] = (usage.carries + usage.targets) / usage.games
    usage["rush_rate"] = usage.rushing_yards / (usage.carries + 10)
    usage["target_rate"] = usage.receiving_yards / (usage.targets + 10)
    v = v.join(usage)
    inj = pd.read_parquet(root / f"injuries_{y}.parquet")
    out = inj[
        (inj.season == y)
        & (inj.game_type == "REG")
        & inj.week.between(1, 17)
        & inj.report_status.eq("Out")
    ]
    v["out"] = out.groupby("gsis_id").week.nunique()
    v["reserve"] = r[r.status.isin(["RES", "PUP"])].groupby("gsis_id").week.nunique()
    v["moved"] = 0
    lost = {}
    for trade in offseason(trades, year).itertuples():
        if pd.isna(trade.pfr_id):
            continue
        match = v.index[v.pfr.eq(trade.pfr_id) & v.team.eq(trade.gave)]
        if len(match) != 1:
            continue
        gid = match[0]
        if not v.at[gid, "moved"]:
            key = (trade.gave, v.at[gid, "position"])
            lost[key] = lost.get(key, 0) + v.at[gid, "carries"] + v.at[gid, "targets"]
        v.loc[gid, ["team", "moved"]] = [trade.received, 1]
    rook = draft[(draft.season == year) & draft.position.isin(["RB", "WR"])].set_index("gsis_id")
    rook = rook[["team", "position", "age", "pick"]].copy()
    rook["sleeper_id"] = rook.index.map(ids)
    rook["capital"] = np.log(300 / rook.pick)
    rook["rookie"] = 1
    d = pd.concat([v, rook], verify_integrity=True)
    if d.sleeper_id.isna().any() or d.sleeper_id.duplicated().any() or d.index.hasnans:
        raise ValueError("Incomplete or ambiguous board")
    d["age"] = d.age.fillna(25)
    d["older"] = (d.age - 27).clip(lower=0)
    d["second_year"] = d.experience.eq(1).astype(int)
    d["vacated"] = [lost.get(x, 0) for x in zip(d.team, d.position)]
    d["year"] = year
    return d.drop(columns=["pfr", "team"]).fillna(0)


def season_panel(frames, data, rate):
    parts = []
    for y, frame in frames.items():
        d = frame.copy()
        d["prior"] = d.fantasy_points + rate * d.receptions
        d = d[(d.prior > 0) | (d.rookie == 1)].copy()
        d["moved_points"] = d.moved * d.prior
        labels = sim.scores(data[y][0], rate)
        d["no_line"] = ~d.index.isin(labels)
        d["target"] = d.index.map(labels).fillna(0)
        d["top"] = d.groupby("position").prior.rank(method="first", ascending=False) <= 36
        parts.append(d.rename_axis("gid").reset_index())
    return pd.concat(parts, ignore_index=True)


def predict(panel, year, columns):
    test = panel[panel.year == year]
    result = pd.Series(index=test.index, dtype=float)
    for pos, d in test.groupby("position"):
        train = panel[(panel.year < year) & (panel.position == pos)]
        if train.empty:
            raise ValueError("Missing prior seasons")
        x = train[columns].to_numpy(float)
        mu = x.mean(0)
        scale = x.std(0)
        scale[scale == 0] = 1
        x = (x - mu) / scale
        z = train.target.to_numpy(float)
        beta = np.linalg.solve(x.T @ x + 20 * np.eye(len(columns)), x.T @ (z - z.mean()))
        result.loc[d.index] = np.maximum(
            0, z.mean() + ((d[columns].to_numpy(float) - mu) / scale) @ beta
        )
    return result


def evaluate(panel, rate):
    boards = {}
    results = []
    for y in range(2021, 2026):
        d = panel[panel.year == y].copy()
        cols = BASE + sum(GROUPS.values(), [])
        d["full"] = predict(panel, y, cols)
        boards[y, rate] = {
            sim.op.POSITIONS.index(pos): list(zip(g.sleeper_id, g.gid, g.full))
            for pos, g in d.sort_values(["full", "sleeper_id"], ascending=[False, True]).groupby(
                "position"
            )
        }
        if rate != 1 or y < 2022:
            continue
        d["fitted"] = predict(panel, y, BASE)
        for group, remove in GROUPS.items():
            d["without_" + group] = predict(panel, y, [c for c in cols if c not in remove])
        results.append(d)
    return boards, pd.concat(results) if results else None


def metrics(d):
    rows = []
    for y, part in [*d.groupby("year"), ("all", d)]:
        groups = {
            "all": part,
            "top36": part[part.top],
            "rookie": part[part.rookie == 1],
            "veteran": part[part.rookie == 0],
            "trade": part[part.moved == 1],
            "vacated": part[part.vacated > 0],
            "injury": part[(part.out + part.reserve) > 0],
            "stat_line": part[~part.no_line],
            **dict(list(part.groupby("position"))),
        }
        for group, g in groups.items():
            for model in ["prior", "fitted", "full", *["without_" + key for key in GROUPS]]:
                err = g[model] - g.target
                rows.append(
                    dict(
                        year=y,
                        group=group,
                        model=model,
                        n=len(g),
                        no_line=g.no_line.sum(),
                        mae=err.abs().mean(),
                        rmse=np.sqrt((err**2).mean()),
                    )
                )
    return pd.DataFrame(rows)


def paired(before, after):
    keys = ["year", "room", "pick"]
    if not before[keys].equals(after[keys]):
        raise ValueError("Different decision sets")
    rows = []
    for name in ("greedy", "policy", "log_greedy", "log_policy"):
        d = before[keys].assign(old=before[name], new=after[name]).dropna()
        for year, part in [*d.groupby("year"), ("all", d)]:
            room = part.groupby("room")[["old", "new"]].mean()
            diff = room.new - room.old
            rows.append(
                dict(
                    year=year,
                    strategy=name,
                    rooms=len(room),
                    turns=len(part),
                    old=room.old.mean(),
                    new=room.new.mean(),
                    delta=diff.mean(),
                    room_se=diff.sem(),
                )
            )
    return pd.DataFrame(rows)


def verify_games(root):
    schedule = pd.read_parquet(root / "schedules.parquet")
    for year in range(2018, 2026):
        games = schedule[
            (schedule.season == year)
            & (schedule.game_type == "REG")
            & schedule.week.between(1, 17)
            & schedule.home_score.notna()
        ]
        stats = pd.read_parquet(root / f"player_stats_{year}.parquet", columns=["game_id", "team"])
        observed = set(zip(stats.game_id, stats.team))
        if len(games) != (255 if year == 2022 else 256) or any(
            (row.game_id, team) not in observed
            for row in games.itertuples()
            for team in (row.home_team, row.away_team)
        ):
            raise ValueError("Incomplete team-game coverage")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("public", "root", "output"):
        ap.add_argument(key, type=Path)
    args = ap.parse_args()
    root = args.root
    verify_games(root)
    data = {y: sim.inputs(root, y) for y in range(2018, 2026)}
    draft = pd.read_parquet(
        root / "draft_picks.parquet",
        columns=["season", "position", "team", "gsis_id", "age", "pick"],
    )
    trades = pd.read_parquet(root / "trades.parquet")
    cross = (
        pd.read_csv(root / "ids.csv", usecols=["gsis_id", "sleeper_id"], dtype=str)
        .dropna()
        .drop_duplicates()
    )
    ids = cross[~cross.gsis_id.duplicated(False)].set_index("gsis_id").sleeper_id
    frames = {y: features(root, y, data[y - 1], draft, trades, ids) for y in range(2019, 2026)}
    args.output.mkdir(parents=True, exist_ok=False)
    boards, results = evaluate(season_panel(frames, data, 1), 1)
    metrics(results).to_csv(args.output / "preseason_scores.csv", index=False, float_format="%.6f")
    rooms, _ = load(args.public)
    for rate in sorted({r.points for r in rooms} - {1}):
        boards.update(evaluate(season_panel(frames, data, rate), rate)[0])
    grades = sim.replay(rooms, data, root, boards)
    sim.summarize(grades).to_csv(
        args.output / "preseason_replay.csv", index=False, float_format="%.6f"
    )

    before = sim.run(rooms, data, root)
    paired(before, grades).to_csv(
        args.output / "preseason_paired.csv", index=False, float_format="%.6f"
    )


if __name__ == "__main__":
    main()
