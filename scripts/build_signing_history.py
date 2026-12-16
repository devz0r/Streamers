"""Every in-season signing of a veteran skill player, 2016 on, with what the
league's own verdict looked like at the time and what happened after.

A signing: a QB/RB/WR/TE on an NFL roster (active, practice squad, reserve or
game-day inactive) in a regular-season week after at least ``MIN_GAP`` weeks
on none, who had scored before (a season of 4+ games). Read from nflverse's
weekly rosters, player stats, snap counts, schedules and OverTheCap contracts
(public data; runs on the runner, which reaches nflverse's downloads).

What the league knew, at the signing:

* ``gap_weeks`` -- regular-season weeks on no roster before it (across
  seasons), ``seasons_since_game`` and ``age``;
* ``left_as`` -- how he left his last roster: the last status before the gap
  (``R01`` injured reserve, ``RET`` retired, ``CUT``, ...);
* ``landed_as`` -- where the new team put him: ``ACT``, ``DEV`` (practice
  squad), ``RES``/``INA``;
* ``apy_pct`` -- the contract's yearly value as a share of the cap
  (OverTheCap; missing where it lists none), ``minimum`` when it is a
  minimum-salary deal;
* ``need`` -- teammates at his position moved to injured reserve in the
  three weeks before, ``lead_share`` -- the busiest teammate's offensive snap
  share over the team's two games before, ``n_regulars`` -- teammates at 40%+.

What happened, the rest of that regular season: ``played`` (an offensive
snap), ``debut_wait`` (team games before his first), ``games``, ``snap_pct``
(mean over the team's games after his debut), ``ppg`` (PPR a game played),
``ptg`` (PPR a team game from the signing on) and ``ratio`` (ppg over his
last full season's).

Prints aggregates and the table itself (public data) between ``=== CSV ===``
markers, for ``data/signing_history.csv``.

    python scripts/build_signing_history.py [first_season] [last_season]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILL = ("QB", "RB", "WR", "TE")
ON = ("ACT", "RES", "INA", "DEV")
MIN_GAP = 3
RAW = Path("data/raw")


def _load(name: str, season: int | None, loader):
    """A cached nflverse table where the sandbox has one, else the download."""
    path = RAW / (f"{name}_{season}.parquet" if season is not None else f"{name}.parquet")
    if path.exists():
        return pd.read_parquet(path)
    import nflreadpy

    fn = getattr(nflreadpy, loader)
    frame = fn(seasons=[season]) if season is not None else fn()
    return frame.to_pandas()


def _contracts() -> pd.DataFrame:
    try:
        c = _load("contracts", None, "load_contracts")
    except Exception as exc:  # noqa: BLE001 - optional
        print(f"contracts unavailable: {type(exc).__name__}")
        return pd.DataFrame()
    print("contract columns:", ", ".join(map(str, c.columns[:30])))
    return c


def build(first: int, last: int) -> pd.DataFrame:
    seasons = list(range(first - 3, last + 1))
    rost, stats, snaps = [], [], []
    for s in seasons:
        try:
            r = _load("rosters_weekly", s, "load_rosters_weekly")
        except Exception as exc:  # noqa: BLE001
            print(f"rosters {s} unavailable: {type(exc).__name__}")
            continue
        r = r[r["position"].isin(SKILL) & r["gsis_id"].notna()]
        if "game_type" in r:
            r = r[r["game_type"].eq("REG")]
        rost.append(r[["season", "week", "team", "gsis_id", "pfr_id", "full_name", "position", "status",
                       "status_description_abbr", "birth_date"]])
        st = _load("player_stats", s, "load_player_stats")
        st = st[st["season_type"].eq("REG")]
        stats.append(st[["player_id", "season", "week", "team", "fantasy_points_ppr"]])
        try:
            sn = _load("snap_counts", s, "load_snap_counts")
            snaps.append(sn[sn["game_type"].eq("REG")][["season", "week", "team", "pfr_player_id", "position",
                                                         "offense_snaps", "offense_pct"]])
        except Exception as exc:  # noqa: BLE001
            print(f"snaps {s} unavailable: {type(exc).__name__}")
    rost = pd.concat(rost, ignore_index=True)
    stats = pd.concat(stats, ignore_index=True).rename(columns={"player_id": "gsis_id"})
    snaps = pd.concat(snaps, ignore_index=True) if snaps else pd.DataFrame()
    pfr = rost.dropna(subset=["pfr_id"]).drop_duplicates("pfr_id").set_index("pfr_id")["gsis_id"]
    if len(snaps):
        snaps["gsis_id"] = snaps["pfr_player_id"].map(pfr)
    sched = _load("schedules", None, "load_schedules")
    sched = sched[sched["game_type"].eq("REG")]
    team_games = pd.concat([sched[["season", "week", "home_team"]].rename(columns={"home_team": "team"}),
                            sched[["season", "week", "away_team"]].rename(columns={"away_team": "team"})])
    contracts = _contracts()

    # The calendar of regular-season weeks, in order, across seasons.
    cal = rost[["season", "week"]].drop_duplicates().sort_values(["season", "week"]).reset_index(drop=True)
    cal["t"] = np.arange(len(cal))
    tix = {(int(a), int(b)): int(t) for a, b, t in cal[["season", "week", "t"]].itertuples(index=False)}
    rost["t"] = [tix[(int(a), int(b))] for a, b in zip(rost["season"], rost["week"])]
    on = rost[rost["status"].isin(ON)]
    played = stats.merge(cal, on=["season", "week"])
    pts = played.groupby(["gsis_id", "season"]).agg(g=("fantasy_points_ppr", "size"),
                                                   ppg=("fantasy_points_ppr", "mean")).reset_index()
    rows = []
    for gid, g in on.groupby("gsis_id"):
        ts = np.sort(g["t"].unique())
        if len(ts) < 2:
            continue
        gaps = np.diff(ts) - 1
        for k in np.where(gaps >= MIN_GAP)[0]:
            t_sign = int(ts[k + 1])
            s, w = (int(x) for x in cal.loc[t_sign, ["season", "week"]])
            if s < first or w < 2:
                continue                                   # a training-camp signing is not in season
            here = g[g["t"] == t_sign].iloc[0]
            before = rost[(rost["gsis_id"] == gid) & (rost["t"] < t_sign)].sort_values("t")
            left = before.iloc[-1] if len(before) else None
            hist = pts[(pts["gsis_id"] == gid) & (pts["season"] < s) & (pts["g"] >= 4)]
            if hist.empty:
                continue
            prior = hist.sort_values("season").iloc[-1]
            games_before = played[(played["gsis_id"] == gid) & (played["t"] < t_sign)]
            last_game_season = int(games_before["season"].max()) if len(games_before) else None
            team = str(here["team"])
            pos = str(here["position"])
            # What the team needed: teammates at his position newly on reserve, and who had the work.
            mates = rost[(rost["team"] == team) & (rost["position"] == pos) & (rost["gsis_id"] != gid)]
            new_res = mates[(mates["t"].between(t_sign - 3, t_sign)) & (mates["status"] == "RES")]["gsis_id"]
            was_act = mates[(mates["t"].between(t_sign - 6, t_sign - 4)) & (mates["status"] == "ACT")]["gsis_id"]
            need = int(len(set(new_res) & set(was_act)))
            lead, regulars = np.nan, np.nan
            if len(snaps):
                prev = team_games[(team_games["team"] == team)].merge(cal, on=["season", "week"])
                prev = prev[prev["t"] < t_sign].sort_values("t").tail(2)
                sn = snaps[(snaps["team"] == team) & (snaps["position"] == pos)].merge(prev[["season", "week"]])
                sn = sn[sn["gsis_id"] != gid]
                if len(sn):
                    share = sn.groupby("gsis_id")["offense_pct"].sum() / max(len(prev), 1)
                    lead, regulars = float(share.max()), int((share >= 0.4).sum())
            # What happened, the rest of that regular season.
            left_games = team_games[(team_games["season"] == s) & (team_games["week"] >= w)]
            # His games for any team after signing (a later move keeps counting).
            mine = played[(played["gsis_id"] == gid) & (played["season"] == s) & (played["week"] >= w)]
            # On the field counts as played even without a stat (a receiver never targeted).
            on_field = set(mine["week"].astype(int))
            if len(snaps):
                sp_all = snaps[(snaps["gsis_id"] == gid) & (snaps["season"] == s) & (snaps["week"] >= w)
                               & (snaps["offense_snaps"] > 0)]
                on_field |= set(sp_all["week"].astype(int))
            n_team = int(len(left_games[left_games["team"] == team]))
            debut = min(on_field) if on_field else None
            debut_wait = int(((left_games["team"] == team) & (left_games["week"] < debut)).sum()) if debut else None
            snap_pct = np.nan
            if len(snaps) and debut:
                sp = snaps[(snaps["gsis_id"] == gid) & (snaps["season"] == s) & (snaps["week"] >= debut)]
                after = left_games[(left_games["team"] == team) & (left_games["week"] >= debut)]
                snap_pct = float(sp["offense_pct"].sum() / max(len(after), 1))
            age = np.nan
            try:
                age = (pd.Timestamp(f"{s}-09-01") - pd.Timestamp(here["birth_date"])).days / 365.25
            except Exception:  # noqa: BLE001
                pass
            apy_pct, value = np.nan, np.nan
            if len(contracts):
                c = contracts
                key = "gsis_id" if "gsis_id" in c else None
                hit = c[c[key] == gid] if key else c[c["player"] == here["full_name"]]
                if "year_signed" in hit:
                    hit = hit[hit["year_signed"].isin([s, s - 1])]
                if len(hit):
                    h = hit.sort_values("year_signed").iloc[-1]
                    apy_pct = float(h.get("apy_cap_pct", np.nan))
                    value = float(h.get("value", np.nan))
            rows.append(dict(
                gsis_id=gid, name=here["full_name"], position=pos, season=s, week=w, team=team,
                gap_weeks=int(gaps[k]), seasons_since_game=(s - last_game_season) if last_game_season else np.nan,
                age=round(age, 1) if np.isfinite(age) else np.nan,
                left_as=(f"{left['status']}/{left['status_description_abbr']}" if left is not None else ""),
                landed_as=str(here["status"]), apy_pct=apy_pct, value=value, need=need,
                lead_share=lead, n_regulars=regulars, prior_season=int(prior["season"]),
                prior_ppg=round(float(prior["ppg"]), 2), team_games_left=n_team,
                played=bool(on_field), debut_wait=debut_wait, games=int(len(on_field)),
                snap_pct=round(snap_pct, 3) if np.isfinite(snap_pct) else np.nan,
                ppg=round(float(mine["fantasy_points_ppr"].mean()), 2) if len(mine) else np.nan,
                ptg=round(float(mine["fantasy_points_ppr"].sum()) / max(n_team, 1), 2),
            ))
    out = pd.DataFrame(rows)
    if len(out):
        out["ratio"] = (out["ppg"] / out["prior_ppg"]).round(3)
        out["minimum"] = out["apy_pct"] < 0.0065
    return out


def report(d: pd.DataFrame) -> None:
    if d.empty:
        print("no signings found")
        return
    real = d[d["prior_ppg"] >= 6]
    print(f"\n{len(d)} in-season signings of skill players who had scored before; {len(real)} averaged 6+ PPR "
          "in their last 4+-game season (the rest of this report)")

    def line(lab, x):
        if len(x) == 0:
            return
        p = x[x["played"]]
        print(f"  {lab:<34} n={len(x):>4}  played {x['played'].mean():>4.0%}  games {x['games'].mean():4.1f} "
              f"of {x['team_games_left'].mean():4.1f}  ppg {p['ppg'].mean():5.1f} (before {p['prior_ppg'].mean():5.1f}, "
              f"median ratio {p['ratio'].median():.2f})  per team game {x['ptg'].mean():4.1f}  "
              f"snap% {p['snap_pct'].mean():.0%}")

    line("all", real)
    for pos in SKILL:
        line(pos, real[real["position"] == pos])
    for lab, m in (("landed on the active roster", real["landed_as"] == "ACT"),
                   ("landed on the practice squad", real["landed_as"] == "DEV"),
                   ("gap 3-8 weeks", real["gap_weeks"].between(3, 8)),
                   ("gap 9-17 weeks", real["gap_weeks"].between(9, 17)),
                   ("gap 18+ weeks (a season or more)", real["gap_weeks"] >= 18),
                   ("left on injured reserve", real["left_as"].str.startswith("RES")),
                   ("left as cut", real["left_as"].str.startswith("CUT")),
                   ("left retired", real["left_as"].str.startswith("RET")),
                   ("age 30+", real["age"] >= 30),
                   ("age under 30", real["age"] < 30),
                   ("minimum deal", real["minimum"] == True),     # noqa: E712
                   ("more than minimum", real["minimum"] == False),     # noqa: E712
                   ("a teammate just went on IR", real["need"] > 0),
                   ("no teammate just on IR", real["need"] == 0),
                   ("a lead with 60%+ of snaps", real["lead_share"] >= 0.6),
                   ("no lead over 60%", real["lead_share"] < 0.6)):
        line(lab, real[m.fillna(False)])
    w = real["debut_wait"].dropna().astype(int).value_counts().sort_index()
    print("  debut wait (team games):", ", ".join(f"{k}: {v}" for k, v in w.items()))
    print("  left as:", real["left_as"].value_counts().head(12).to_dict())


def main() -> None:
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 2016
    last = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
    d = build(first, last)
    report(d)
    print("\n=== CSV ===")
    print(d.to_csv(index=False), end="")
    print("=== END ===")


if __name__ == "__main__":
    main()
