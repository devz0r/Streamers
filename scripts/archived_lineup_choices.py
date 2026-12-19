"""Compare actual editor starter sets on the last page before the first NFL kickoff."""
import json

import pandas as pd

from build_skill_tails import EDITOR, ROOT, git, normalize_name, normalize_team, weekly
from streamer.config import get_config
from streamer.league.model import NON_STARTING_SLOTS
from streamer.roster import deadlines


def presets(doc):
    choices = []
    for key in ("win", "pts"):
        ids = doc["presets"][key]
        if (len(ids) != len(doc["slots"]) or len(set(ids)) != len(ids)
                or any(i < 0 or i >= len(doc["players"]) for i in ids)):
            return "incomplete"
        if any(doc["players"][i]["l"] or doc["players"][i]["f"] for i in ids):
            return "locked"
        choices.append(set(ids))
    return "same" if choices[0] == choices[1] else "changed"


def scores(profile):
    cfg = get_config(profile)
    roster = pd.read_parquet(cfg.raw_dir / "rosters_weekly_2026.parquet",
                             columns=["gsis_id", "full_name", "team", "position", "week"])
    roster["team"] = roster.team.map(normalize_team)
    roster["name"] = roster.full_name.map(normalize_name)
    key = ["week", "team", "position", "name"]
    roster = roster.rename(columns={"gsis_id": "player"})[key + ["player"]].drop_duplicates()
    roster = roster[~roster.duplicated(key, keep=False)]
    labels = weekly.observations(cfg, 2026, weekly.calendar(cfg.raw_dir, 2026))
    joined = roster.merge(labels[weekly.KEY + ["score"]], on=weekly.KEY, validate="m:1")
    labels = joined.set_index(key).score.to_dict()
    units = pd.read_parquet(cfg.results_dir / "history.parquet",
                            columns=["season", "week", "team", "position", "actual_points"])
    for r in units[units.season == 2026].dropna().itertuples():
        labels[r.week, normalize_team(r.team), r.position, "unit"] = r.actual_points
    return labels


def difference(doc, week, labels):
    win, pts = (set(doc["presets"][k]) for k in ("win", "pts"))
    delta = 0.
    for i in sorted(win ^ pts):
        p = doc["players"][i]
        key = week, normalize_team(p["tm"]), p["pos"], normalize_name(p["n"])
        delta += labels.get(key, float("nan")) * (1 if i in win else -1)
    return round(delta, 6)


def check_matchup(doc, week, profile, labels):
    """Only estimate outcomes when weekly points and both record changes reconcile."""
    def load(w):
        snap = json.loads(git("show", f"7dbfa653:data/leagues/{profile}/week_{w}.json"))
        return snap["matchup"], {t["team_id"]: t for t in snap["teams"]}

    match, teams = load(week)
    _, after = load(week+1)
    mine, rival = match["my_team_id"], match["opponent_team_id"]
    if match["week"] != week:
        return "week mismatch"
    totals = {}
    for i in (mine, rival):
        totals[i] = round(after[i]["points_for"] - teams[i]["points_for"], 6)
        if totals[i] <= 0:
            return "missing score"
    for i, j in ((mine, rival), (rival, mine)):
        for field, expected in (("wins", totals[i] > totals[j]), ("losses", totals[i] < totals[j]),
                                ("ties", totals[i] == totals[j])):
            if after[i][field] - teams[i][field] != int(expected):
                return "record mismatch"

    def points(pos, team, name):
        identity = "unit" if pos in ("DST", "K") else normalize_name(name)
        return labels.get((week, normalize_team(team), pos, identity), float("nan"))

    starters = [p for p in teams[mine]["roster"] if p["slot"] not in NON_STARTING_SLOTS]
    actual = sum(points(p["position"], p["team"], p["name"]) for p in starters)
    if len(starters) != len(doc["slots"]) or round(actual, 6) != totals[mine]:
        return "starter total mismatch"
    results = []
    for key in ("win", "pts"):
        rows = [doc["players"][i] for i in doc["presets"][key]]
        total = round(sum(points(p["pos"], p["tm"], p["n"]) for p in rows), 6)
        if pd.isna(total):
            return "unresolved"
        results.append("W" if total > totals[rival] else "L" if total < totals[rival] else "T")
    return "/".join(results)


def archive():
    labels = {p: scores(p) for p in ("espn", "yahoo")}
    manifest = pd.read_csv(ROOT / "reports/tail_archive.csv")
    _, cuts = deadlines.calendar(get_config("espn"), 2026)
    for week in range(3, 15):
        row = manifest[manifest.week == week].sort_values("saved_et").iloc[0]
        if pd.Timestamp(row.saved_et) >= cuts[week][0]:
            raise ValueError("Late archive")
        html = git("show", f"{row.commit}:docs/week_{week}.html")
        choices = {profile: json.loads(data) for profile, data in EDITOR.findall(html)}
        for profile in ("espn", "yahoo"):
            doc = choices.get(profile)
            status = presets(doc) if doc else "missing"
            delta = difference(doc, week, labels[profile]) if status in ("same", "changed") else None
            check = check_matchup(doc, week, profile, labels[profile]) if status == "changed" else ""
            yield dict(estimated_win_vs_pts=check, week=week, profile=profile, commit=row.commit, result=status, points_delta=delta)


if __name__ == "__main__":
    print(pd.DataFrame(archive()).to_csv(index=False), end="")
