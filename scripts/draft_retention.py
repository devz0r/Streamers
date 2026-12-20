"""2026 retrospective. Private boards stay local. Only aggregate output."""

import json
from pathlib import Path
import subprocess

import pandas as pd

from streamer.config import load_config
from streamer.roster.game_log import _frames
from streamer.roster.players import normalize_name
from streamer.teams import normalize_team

ROOT = Path(__file__).resolve().parents[1]
PRE = dict(
    enumerate(
        "9dfac690 39e1765b 6034352b df61ae9a e10ce983 315c7355 c4e6f95d b116fabc 6cfcf8f8 7cc4509a 9ca71fee a61ee95b".split(),
        3,
    )
)
END = "5e64630f"


def snapshot(lg, week, ref):
    return json.loads(
        subprocess.check_output(
            ["git", "show", f"{ref}:data/leagues/{lg}/week_{week}.json"], cwd=ROOT
        )
    )


def identify(board, snap):
    groups = board.groupby("seat").pid.agg(set)
    seats = {}
    for team in snap["teams"]:
        ids = {str(p["player_id"]) for p in team["roster"]}
        scores = groups.map(lambda pool: len(pool & ids))
        if scores.max() < 8 or (scores == scores.max()).sum() != 1:
            raise ValueError("Ambiguous seat")
        seats[team["team_id"]] = scores.idxmax()
    if set(seats.values()) != set(groups.index) or len(seats) != len(groups):
        raise ValueError("Incomplete mapping")
    return seats


def wire(players, score, depth=3):
    """Mean among observed lines of top projected options. Never backfill."""
    eligible = [p for p in players if (p.get("platform_projection") or 0) > 0]
    top = sorted(eligible, key=lambda p: -p["platform_projection"])[:depth]
    observed = pd.Series([score(p) for p in top], dtype=float).dropna()
    return observed.mean() if len(observed) >= 2 else None


def read(lg, directory, depth=3):
    n, rounds = (10, 16) if lg == "espn" else (14, 15)
    board = pd.read_csv(directory / f"{lg}.csv", dtype=str).rename(
        columns={"platform_player_id": "pid"}
    )
    board = (
        board.astype(dict(seat=int, overall=int, round=int))
        .sort_values("overall")
        .reset_index(drop=True)
    )
    if (
        board.overall.tolist() != list(range(1, n * rounds + 1))
        or board.pid.nunique() != len(board)
        or not board.platform.eq(lg).all()
        or not board.season.eq("2026").all()
        or not board["round"].eq((board.overall - 1) // n + 1).all()
        or not all(
            r.seat == (i % n + 1 if i // n % 2 == 0 else n - i % n) for i, r in board.iterrows()
        )
    ):
        raise ValueError("Require complete unique snake board")
    board["depth"] = board.groupby(["seat", "position"]).cumcount() + 1
    board["group"] = board.position
    for pos in ["QB", "TE", "K", "DST"]:
        board.loc[(board.position == pos) & (board.depth > 1), "group"] = pos + "2+"
    seats = identify(
        board, snapshot(lg, 1, "f04a07a5c") if lg == "espn" else snapshot(lg, 3, "499df394d")
    )
    stats, _ = _frames(load_config(profile=lg), 2026)
    pts = stats.set_index(["week", "_team", "_name"]).fantasy_points_ppr.to_dict()
    hist = pd.read_parquet(ROOT / f"results/{lg}/history.parquet")
    dst = {
        (r.week, normalize_team(r.team)): r.actual_points
        for r in hist.itertuples()
        if r.season == 2026 and r.position == "DST"
    }
    games = pd.read_parquet(ROOT / "data/raw/schedules.parquet")
    games = games[(games.season == 2026) & (games.game_type == "REG")]
    kickoff = (
        pd.to_datetime(games.gameday + " " + games.gametime)
        .dt.tz_localize("America/New_York")
        .groupby(games.week)
        .min()
    )

    def before(platform, w, ref):
        data = snapshot(platform, w, ref)
        if (
            data["week"] != w
            or data["season"] != 2026
            or pd.Timestamp(data["synced_at"]) >= kickoff[w]
        ):
            raise ValueError("Wire snapshot outside pregame window")
        return data

    rows = []
    for w in range(3, 15):

        def score(p):
            tm = normalize_team(p["team"]) if p["team"] else ""
            if p["position"] == "DST":
                return dst.get((w, tm))
            return pts.get((w, tm, normalize_name(p["name"])))

        ref = PRE[w] if lg == "espn" else {3: None, 9: "92a9bc6b"}.get(w, PRE[w])
        fa = before(lg, w, ref)["free_agents"] if ref else []
        if lg == "yahoo" and ref:
            # Yahoo wire snapshots lack projections. Rank by the same public
            # athlete's ESPN projection, then score on Yahoo's own sheet.
            e = before("espn", w, PRE[w])

            def identity(p):
                pos = p["position"]
                return (
                    normalize_team(p["team"] or ""),
                    pos,
                    normalize_name(p["name"]) if pos != "DST" else "",
                )

            forecasts = {
                identity(p): p.get("platform_projection")
                for p in e["free_agents"] + [p for t in e["teams"] for p in t["roster"]]
            }
            fa = [dict(p, platform_projection=forecasts.get(identity(p))) for p in fa]
        benchmarks = {
            pos: wire([p for p in fa if p["position"] == pos], score, depth)
            for pos in board.position.unique()
        }
        snap = snapshot(lg, w, END)
        roster = {
            str(p["player_id"]): (seats[t["team_id"]], p)
            for t in snap["teams"]
            for p in t["roster"]
        }
        for r in board.itertuples():
            seat, p = roster.get(r.pid, (None, None))
            own = seat == r.seat
            start = own and p["slot"] in snap["slots"]
            rows.append(
                dict(
                    pid=r.pid,
                    week=w,
                    own=own,
                    start=start,
                    anywhere=p is not None,
                    points=score(p) if start else None,
                    base=benchmarks[r.position],
                )
            )
    week = pd.DataFrame(rows)
    week["net"] = week.points - week.base
    totals = week.groupby("pid").agg(
        starts=("start", "sum"),
        scored=("points", "count"),
        paired=("net", "count"),
        surplus=("net", "sum"),
    )
    out = board.join(totals, on="pid")
    for w in (3, 8, 14):
        out[f"held{w}"] = out.pid.map(week[week.week == w].set_index("pid").own)
    out["rostered14"] = out.pid.map(week[week.week == 14].set_index("pid").anywhere)
    return out


def compare(board, groups, n):
    pairs = []
    used = set()
    for i, r in board.iterrows():
        if r.group not in groups:
            continue
        later = board.iloc[i + 1 : i + 1 + n]
        options = later[later.position.isin(["RB", "WR"]) & (later.seat != r.seat)]
        options = options[~options.index.isin(used)]
        if not options.empty:
            used.add(options.index[0])
            pairs.append((i, options.index[0]))
    return pairs


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--depth", type=int, default=3, choices=[3, 5])
    args = parser.parse_args()
    for league, size in [("espn", 10), ("yahoo", 14)]:
        b = read(league, args.directory, args.depth)
        print(league)
        cols = ["held3", "held8", "held14", "rostered14", "starts", "scored", "paired", "surplus"]
        b["picks"] = 1
        for key in [b.group, (b["round"] - 1) // 4 + 1]:
            print(b.groupby(key)[["picks"] + cols].sum().round(1).to_string())
        for group in ["QB2+", "TE2+", "K", "DST", "DST2+"]:
            pairs = compare(b, [group], size)
            if pairs and not any(b.loc[[i for i, j in pairs], "paired"]):
                print(group, "no observed surplus comparison")
                continue
            if pairs:
                print(group, len(pairs), "pairs")
                diffs = [b.at[i, "surplus"] - b.at[j, "surplus"] for i, j in pairs]
                if len(pairs) > 1:
                    print(
                        "leave one range",
                        round(sum(diffs) - max(diffs), 1),
                        round(sum(diffs) - min(diffs), 1),
                    )
                print("difference", round(sum(diffs), 1))
                for ix in zip(*pairs):
                    print(b.loc[list(ix), cols].sum().astype(float).round(1).tolist())
