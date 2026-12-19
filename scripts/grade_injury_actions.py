"""Aggregate observed starter changes and conditional wins against leaving an inactive in."""
from collections import Counter
import json

import pandas as pd

from audit_weekly_projections import observations
from streamer.config import get_config
from streamer.league.store import load_snapshot, snapshot_path
from streamer.roster import deadlines, injury_roles


def margin(cfg, year, week):
    """Use settled, consecutive regular-season records or a confirmed single-week playoff."""
    if not all(snapshot_path(cfg, w).exists() for w in (week, week+1)):
        return None
    a, b = (load_snapshot(cfg, w) for w in (week, week+1))
    m = a.matchup
    if not m or m.week != week or a.season != year or b.season != year:
        return None
    ids = (m.my_team_id, m.opponent_team_id)
    rules = b.rules or {}
    if week > int(rules.get("regular_season_weeks") or 14):
        if rules.get("playoff_round_weeks") != 1:
            return None
        for r in rules.get("playoff_results", []):
            if (r.get("week") == week and set(r.get("teams", [])) == set(ids)
                    and r.get("winner") == ids[0] and m.my_points and m.opp_points):
                return round(m.my_points-m.opp_points, 6)
        return None
    if not all(set(ids) <= {t.team_id for t in snap.teams} for snap in (a, b)):
        return None
    us, them = [b.team(i).points_for-a.team(i).points_for for i in ids]
    if min(us, them) <= 0:
        return None
    for i, j in (ids, ids[::-1]):
        if b.team(i).wins-a.team(i).wins == 1 and b.team(j).losses-a.team(j).losses == 1:
            if (us > them) == (i == ids[0]):
                return round(us-them, 6)
    return None


def result(entry, games, labels):
    week = entry["week"]
    pair = [games.get((week, entry[k+"_team"])) for k in ("starter", "backup")]
    if not all(pair):
        return "pending", None
    kicks = [g[0] for g in pair]
    at = deadlines.utc(entry["at"])
    if not (at < min(kicks) and at < deadlines.utc(entry["deadline"])):
        return "invalid", None
    if not deadlines.utc(entry.get("observed")) >= max(kicks):
        return "pending", None
    if not entry.get("executed"):
        return "not_matched", None
    starter, backup = [labels.get((entry[k+"_team"], entry[k])) for k in ("starter", "backup")]
    if not starter or not backup or pd.isna(backup["score"]) or starter["source"] == "unknown":
        return "matched_pending", None
    if starter["source"] != "inactive":
        return "matched_without_inactive", None
    return "matched_inactive", backup["score"]


def grade(cfg):
    path = cfg.results_dir / "injury_actions.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    counts = Counter(plans=len(data), graded_matchups=0, estimated_wins_saved=0)
    for year, week in sorted({(r["season"], r["week"]) for r in data.values()}):
        games, _ = deadlines.calendar(cfg, year)
        labels = {}
        try:
            schedule = injury_roles.schedule(cfg, year, week)
            slate = schedule[schedule.week == week]
            if len(slate) and all(games.get((week, t)) and games[week, t][3] for t in slate.team):
                obs = observations(cfg, year, slate)
                labels = obs.dropna(subset=["player"]).set_index(["team", "player"])[["source", "score"]].to_dict("index")
        except (FileNotFoundError, ValueError):
            pass
        gains = {}
        for row in data.values():
            if (row["season"], row["week"]) != (year, week):
                continue
            status, points = result(row, games, labels)
            counts[status] += 1
            if points is not None:
                gains[row["backup"]] = points
        if gains:
            diff = margin(cfg, year, week)
            if diff is not None:
                counts["graded_matchups"] += 1
                counts["estimated_wins_saved"] += int(0 < diff < sum(gains.values()))
    if not counts["graded_matchups"]:
        counts["estimated_wins_saved"] = None
    return dict(counts)


if __name__ == "__main__":
    for profile in ("espn", "yahoo"):
        print(profile, grade(get_config(profile)))
