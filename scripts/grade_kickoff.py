"""Paired bench decisions on walked-forward skill lineups. See DECISIONS.md."""

import argparse
import pickle
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pandas as pd

from streamer.config import get_config
from streamer.roster import kickoff, league_replay as lr, lineup, ros_backtest
from streamer.roster.locked import kickoff_utc
from streamer.roster.projections import load_history
from streamer.teams import normalize_team


def events(cfg, season, schedules):
    frame = pd.read_parquet(cfg.raw_dir / f"pbp_{season}.parquet", columns=["game_id", "end_clock_time", "time_of_day"])
    times = frame[["time_of_day", "end_clock_time"]].apply(pd.to_datetime, utc=True, errors="coerce", format="mixed")
    last = times.max(axis=1).groupby(frame.game_id).max()
    clocks = {}
    for g in schedules.query("season == @season and game_type == 'REG' and week <= 14").itertuples():
        start = kickoff_utc(g.gameday, g.gametime)
        end = last.get(g.game_id)
        if start is None or pd.isna(end) or end < start + timedelta(hours=2):
            continue
        for team in (g.home_team, g.away_team):
            clocks[g.week, normalize_team(team)] = start, end + timedelta(minutes=10)
    roster = ros_backtest.rosters(cfg, season)
    active = {(r.week, r.gsis_id, normalize_team(r.team)): r.status == "ACT"
              for r in roster.itertuples() if r.status in ("ACT", "INA")}
    return clocks, active


def assignments(starters):
    return {p.player_id: slot for slot, group in starters.items() for p in group}


def fixed_plan(initial, rows, week, active):
    """Execute the preassigned backups in deadline order, each FLEX bridge once."""
    current = {slot: list(group) for slot, group in initial.items()}
    plans = lineup.swap_plan(initial, rows)
    for starter, backup, _ in sorted(plans, key=lambda plan: lineup._kick(plan[0])):
        if active.get((week, starter.player_id, starter.team)) is not False:
            continue
        slot = assignments(current)[starter.player_id]
        reach = lineup._reach(backup, slot, starter, current, lineup._kick(starter))
        if reach is None:
            continue
        group = current[slot]
        if reach is True:
            group[group.index(starter)] = backup
        else:
            bridge, flex = reach
            current[flex][current[flex].index(bridge)] = backup
            group[group.index(starter)] = bridge
    return assignments(current)


def evaluate(week, roster, opponent, slots, clocks, active, points, sims, seed):
    rows = [p for p in roster if lr._plays(p)]
    if any((week, p.team) not in clocks for p in rows + opponent):
        return None
    starts = {p.player_id: clocks[week, p.team][0] for p in rows + opponent}
    rows = [replace(p, kickoff=starts[p.player_id].isoformat(), slot="BN") for p in rows]
    opp = [replace(p, kickoff=starts[p.player_id].isoformat(), slot="BN") for p in opponent]
    # best_lineup has already chosen the other side's starters.
    fixed = assignments(lineup.best_by_key(opp, slots, lambda p: p.week_value).starters)
    opp = [replace(p, slot=fixed[p.player_id]) for p in opp]
    initial = lineup.optimise(rows, slots, opp, n_sims=sims, seed=seed).best_win.starters
    pre = assignments(initial)
    baseline = fixed_plan(initial, rows, week, active)

    def observe(p, now, slots_now):
        end = clocks[week, p.team][1]
        final = points.get((week, p.player_id), 0.0) if end <= now else None
        announced = now >= starts[p.player_id] - lineup.INACTIVES_LEAD
        status = active.get((week, p.player_id, p.team)) if announced else None
        return kickoff.update(p, now, slots_now.get(p.player_id, "BN"), status, final)

    policies = {arm: dict(pre) for arm in ("refresh", "coverage", "dynamic")}
    last_info = None
    decisions = 0
    scratch = any(active.get((week, p.player_id, p.team)) is False and p.player_id in pre for p in rows)
    pivots = 0
    for start in sorted({starts[p.player_id] for p in rows}):
        now = start - timedelta(minutes=5)
        # No decision relies on a future inactive, a live final or another
        # team-week. Reuse the previous choice between information updates.
        info = tuple((p.player_id, p.play_probability, p.status, p.actual_points)
                     for p in (observe(r, now, pre) for r in rows + opp)
                     if p.actual_points is not None or p.status == "OUT"
                     or (p.status in ("Q", "D") and p.play_probability == 1.0))
        if not info or info == last_info:
            continue
        last_info = info
        target = [observe(p, now, fixed) for p in opp]
        decisions += 1
        candidates = {}
        for arm, prior in policies.items():
            mine = [observe(p, now, prior) for p in rows]
            if arm == "refresh":
                pick = lineup.optimise(mine, slots, target, n_sims=sims, seed=seed).best_win.starters
            else:
                locked = tuple((p.player_id, p.slot) for p in mine if p.locked)
                if locked not in candidates:
                    candidates[locked] = kickoff.decide(mine, slots, target, sims, seed)
                choice = candidates[locked]
                pick = choice.starters if arm == "dynamic" else choice.expected_starters
                if arm == "dynamic" and choice.margin_range is not None:
                    pivots += 1
            new = assignments(pick)
            assert all(new.get(p.player_id) == prior.get(p.player_id) for p in mine if p.locked)
            assert len(new) == sum(map(len, pick.values()))
            policies[arm] = new

    def score(ids):
        return sum(points.get((week, pid), 0.0) for pid in ids)

    against = score(fixed)
    result = {"decisions": decisions, "against": against, "scratch": int(scratch), "pivots": pivots}
    for arm, chosen in {"static": baseline, **policies}.items():
        actual = score(chosen)
        result[arm] = actual
        result[arm + "_win"] = float(actual > against) + 0.5 * (actual == against)
        result[arm + "_changed"] = int(set(chosen) != set(baseline))
        result[arm + "_vs_refresh"] = int(set(chosen) != set(policies["refresh"]))
    result["pivot"] = int(set(policies["dynamic"]) != set(policies["coverage"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=lr.FORMATS)
    parser.add_argument("weekly", type=Path)
    parser.add_argument("season", type=int)
    parser.add_argument("out", type=Path)
    parser.add_argument("--leagues", type=int, default=24)
    parser.add_argument("--sims", type=int, default=2000)
    args = parser.parse_args()
    cfg = get_config(args.profile)
    lineup.use_profile(cfg)
    fmt = lr.FORMATS[args.profile]
    season = args.season
    schedules = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    clocks, active = events(cfg, season, schedules)
    points = lr.points_by_week(load_history(cfg), season)
    weekly = pickle.loads(args.weekly.read_bytes())
    per_week = {w: weekly[season, w] for w in range(1, 18)}
    byes = ros_backtest.byes(schedules, season, list(per_week))
    results = []

    def choose(week, roster, opponent):
        result = evaluate(week, roster, opponent, fmt.slot_counts, clocks, active, points,
                          args.sims, seed * 100 + week)
        if result is not None:
            results.append(dict(season=season, league=seed, week=week, **result))
        # Keep the same waiver order and opponents for every policy.
        return lr.best_lineup(roster, fmt.slot_counts)

    for i in range(args.leagues):
        seed = 1000 * season + i
        lr.play(season, seed, per_week, points, byes, cfg, fmt=fmt, checkpoints=(),
                chooser={i % fmt.n_teams: choose}, win_sims=100)
        pd.DataFrame(results).to_csv(args.out, index=False)
        print(args.profile, season, i + 1, len(results), flush=True)


if __name__ == "__main__":
    main()
