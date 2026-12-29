"""Replay the draft strategies on every season since 2013, priced by late-summer full-PPR ADP.

Offline research only. Prices are Fantasy Football Calculator's 12-team PPR averages, one saved
JSON file per year. Individual drafts are not published, so rooms are sampled from each player's
average and spread. Writes one row per simulated seat and strategy, as draft_scoring_market does.
"""

import argparse
import json
import re
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import draft_scoring_market as ds
import market_anchor as ma
import numpy as np
import pandas as pd
import player_title as pt
import rank_draft as rd

from streamer.teams import CURRENT_TEAMS, normalize_team

fd, td = pt.fd, pt.td
FIRST, LAST, SCORED = 2010, 2025, 2013
THIN = {2012}  # Only 92 skill players listed: trains later forecasts, never scored.
ROOMS = 60
DEPTH = {"QB": 40, "RB": 95, "WR": 110, "TE": 40}
UNITS = {"DEF": "DST", "PK": "K"}
# The site uses current or familiar names, the rosters use the name at the time.
NAMES = {
    "beaniewells": "chriswells",
    "chigokonkwo": "chigoziemokonkwo",
    "gabedavis": "gabrieldavis",
    "hollywoodbrown": "marquisebrown",
    "joshuapalmer": "joshpalmer",
    "kennygainwell": "kennethgainwell",
    "robbiechosen": "robbyanderson",
    "timwright": "timothywright",
}
POLICIES = ("adp", "roster", "scarcity", *rd.RULES, *ds.LOCAL, ds.SEARCH)


def clean(name):
    name = re.sub(r"[^a-z ]", "", name.lower().replace("-", " "))
    return re.sub(r" (jr|sr|ii|iii|iv|v)$", "", name.strip()).replace(" ", "")


def sample_rooms(board, year):
    """Player x room pick numbers, 181 when undrafted, from each listed average and spread."""
    rng = np.random.default_rng([year, 5077])
    shape = (len(board), ROOMS)
    picks = rng.normal(board.adp.to_numpy()[:, None], board.stdev.to_numpy()[:, None], shape)
    ranks = picks.argsort(axis=0, kind="stable").argsort(axis=0) + 1.0
    return np.minimum(ranks, 181)


def identify(board, rosters):
    """GSIS id by name and position, using the team only to split namesakes."""
    known = rosters.assign(key=rosters.full_name.map(clean), club=rosters.team.map(normalize_team))
    out = []
    for p in board.itertuples():
        key = clean(p.name)
        named = known.key.isin([key, NAMES.get(key, key)])
        same = known[named & (known.position == p.position)]
        if same.gsis_id.nunique() > 1:
            same = same[same.club == normalize_team(p.team)]
        out.append(same.gsis_id.iloc[0] if same.gsis_id.nunique() == 1 else None)
    return out


def pool_for(ffc, root, year):
    """Price board for one year. Later rosters only supply ids, never prices or order."""
    board = pd.DataFrame(json.loads((ffc / f"{year}.json").read_text())["players"])
    board["position"] = board.position.replace(UNITS)
    rosters = pd.read_parquet(root / f"rosters_weekly_{year}.parquet")
    rosters = rosters[rosters.gsis_id.notna() & rosters.full_name.notna()]
    rosters = rosters.assign(position=rosters.position.replace({"HB": "RB", "FB": "RB"}))
    opening = rosters[rosters.week == rosters.week.min()]
    unit = ~board.position.isin(fd.SKILL)
    # A drafted player who was cut before playing is a real bust, so look back a year for them.
    before = pd.read_parquet(root / f"rosters_weekly_{year - 1}.parquet").dropna(
        subset=["gsis_id", "full_name"]
    )
    board["pid"] = [a or b for a, b in zip(identify(board, rosters), identify(board, before))]
    clubs = board.team.map(normalize_team)
    board.loc[unit, "pid"] = (board.position + ":" + clubs)[unit]
    missed = board[board.pid.isna()]
    board = board.assign(rooms=list(sample_rooms(board, year))).dropna(subset=["pid"])
    board = board.sort_values("adp").drop_duplicates("pid")
    pool = {p.pid: (p.position, p.rooms, None) for p in board.itertuples()}
    if year not in THIN:
        # Beyond the listed players, veterans follow last season's points, then the rest.
        last = pt.production(root, year - 1, "espn").prior
        spare = opening[opening.position.isin(fd.SKILL) & ~opening.gsis_id.isin(pool)]
        spare = spare.drop_duplicates("gsis_id").assign(
            points=lambda x: x.gsis_id.map(last).fillna(0)
        )
        counts = Counter(v[0] for v in pool.values())
        extra = []
        for pos, g in spare.sort_values(["points", "gsis_id"], ascending=[False, True]).groupby(
            "position"
        ):
            extra.append(g.head(max(0, DEPTH[pos] - counts[pos])))
        extra = pd.concat(extra).sort_values(["points", "gsis_id"], ascending=[False, True])
        for i, p in enumerate(extra.itertuples()):
            pool[p.gsis_id] = (p.position, np.full(ROOMS, 181 + i / 10), None)
    for pos in ("DST", "K"):
        for i, team in enumerate(CURRENT_TEAMS):
            pool.setdefault(f"{pos}:{team}", (pos, np.full(ROOMS, 185 + i / 10), None))
    return pool, missed[["name", "position", "adp"]].assign(year=year)


def inputs(original, positions):
    """Weekly inputs with each player at the drafted position.

    The stats files carry the latest position, such as tight end for Jordan Matthews in 2015.
    """

    def load(folder, profile, year):
        data = original(folder, profile, year)
        for rows in data.rows.values():
            rows[:] = [
                replace(p, position=positions[p.player_id])
                if positions.get(p.player_id, p.position) != p.position
                else p
                for p in rows
            ]
        return data

    return load


def loosen(pool, spread):
    """Scale how far each room strays from a player's average price, leaving the average alone."""
    return {
        k: (pos, row.mean() + spread * (row - row.mean()), value)
        for k, (pos, row, value) in pool.items()
    }


def simulate(job):
    positions = {k: v[0] for k, v in job["pool"].items() if v[0] in fd.SKILL}
    with patch.object(fd, "inputs", inputs(fd.inputs, positions)):
        return ds.simulate(job)


def panel_for(pools, root, profile):
    """One row per listed player and year: what was known before the season, then the result."""
    years = sorted(pools)
    stats = {y: pt.production(root, y, profile) for y in range(years[0] - 1, years[-1] + 1)}
    with tempfile.TemporaryDirectory() as empty:
        # July free-agent lists start in 2020, so no year uses them.
        for y in years:
            (Path(empty) / f"{y}.csv").write_text("gsis_id,team\n")
        return pd.concat(
            [pt.cohort(pools[y], root, Path(empty), y, stats[y - 1], stats[y]) for y in years],
            ignore_index=True,
        )


def build(ffc, root, weekly, years, reps, policies):
    found = {y: pool_for(ffc, root, y) for y in range(FIRST, LAST + 1)}
    pools = {y: p for y, (p, _) in found.items()}
    histories, jobs, frames = {}, [], []
    for y, pool in pools.items():
        s = pt.production(root, y, "espn").join(
            pt.production(root, y, "yahoo").prior.rename("other")
        )
        # estimate() wants PPR points and touchdown counts: the profiles differ by two a score.
        histories[y] = (
            pool,
            {k: (g, p, (o - p) / 2) for k, g, p, o in s[["games", "prior", "other"]].itertuples()},
        )
    for profile, fmt in fd.dr.lr.FORMATS.items():
        panel = panel_for(pools, root, profile)
        history = pd.DataFrame(columns=["profile", "year"])
        proposals = pd.DataFrame(columns=["profile", "season"])
        for y in range(FIRST + 1, max(years) + 1):
            price = td.estimate(pools[y], histories, y, profile)
            d = pt.forecast(panel, y).rename(columns={"mean": "player_ppg", "price": "adp"})
            d["profile"] = profile
            d["phase"] = d.adp.map(lambda x, n=fmt.n_teams: ma.phase(np.ceil(x / n)))
            d["player_weeks"] = 17 * d.prob
            d["price_ppg"] = [price[k][0] for k in d.pid]
            d["price_weeks"] = [17 * price[k][1] for k in d.pid]
            params = ma.parameters(history, proposals, profile, y)
            d = ma.blend(d, params)
            local = ma.Selector(d, params, profile)
            if y in years:
                past = history.assign(error=history.ppg - history.player_ppg).dropna(
                    subset=["error"]
                )
                shocks = {p: (v - v.mean()).to_numpy() for p, v in past.groupby("position").error}
                known = dict(zip(d.pid, zip(d.player_ppg, d.prob)))
                frames.append(d)
                for rep in reps:
                    jobs.append(
                        dict(
                            market="ffc",
                            profile=profile,
                            season=y,
                            rep=rep,
                            pool=pools[y],
                            model=(known, shocks, price),
                            local=local,
                            frame=d,
                            weekly=weekly,
                            policies=policies,
                        )
                    )
            if y not in THIN:
                turns = ma.fixed_boards(pools[y], profile, y, local)
                made = turns[(turns.policy == "local_anchor") & (turns.pick != turns.base)]
                error = d.set_index("pid").eval("anchor - points")
                made = made.assign(optimism=made.pick.map(error) - made.base.map(error))
                proposals = (
                    made if proposals.empty else pd.concat([proposals, made], ignore_index=True)
                )
            history = d if history.empty else pd.concat([history, d], ignore_index=True)
    return jobs, pd.concat(frames), pd.concat([m for _, m in found.values()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("ffc", "root", "weekly", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--years", type=int, nargs="+", default=list(range(SCORED, LAST + 1)))
    parser.add_argument("--policies", nargs="+", default=list(POLICIES))
    parser.add_argument("--reps", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--spread", type=float, default=1.0, help="Opponents' distance from ADP")
    a = parser.parse_args()
    if min(a.years) < SCORED or a.policies[0] != "adp":
        parser.error("Scored seasons start in 2013 and adp comes first")
    jobs, _, _ = build(a.ffc, a.root, a.weekly, a.years, a.reps, tuple(a.policies))
    jobs = [{**j, "pool": loosen(j["pool"], a.spread)} for j in jobs]
    with ProcessPoolExecutor(max_workers=a.workers) as executor:
        batches = list(executor.map(simulate, jobs))
    pd.DataFrame([r for b in batches for r in b]).to_csv(
        a.output, index=False, float_format="%.6f", mode="x"
    )


if __name__ == "__main__":
    main()
