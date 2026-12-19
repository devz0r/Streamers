"""Audit direct bench cover encoded in the ordinary pre-week editor."""
import json

import pandas as pd

from build_skill_tails import EDITOR, ROOT, git, normalize_name, normalize_team, weekly
from streamer.config import get_config
from streamer.roster import deadlines


def plan(doc):
    if "cover" not in doc:
        return "unavailable", []
    picks = doc["presets"]["win"]
    if len(picks) != len(doc["slots"]) or len(set(picks)) != len(picks) or any(i < 0 for i in picks):
        return "incomplete", []
    used = set(picks)
    pairs = []
    for slot, i in zip(doc["slots"], picks):
        if doc["players"][i]["l"] or doc["players"][i]["f"]:
            return "locked", []
        choices = doc["cover"].get(str(i), {}).get(slot, [])
        j = next((j for j in choices if j not in used), None)
        if j is not None:
            used.add(j)
            pairs.append((i, j))
    return "available", pairs


def archive():
    manifest = pd.read_csv(ROOT / "reports/lineup_presets.csv")
    for profile, batch in manifest.groupby("profile"):
        cfg = get_config(profile)
        _, cuts = deadlines.calendar(cfg, 2026)
        roster = pd.read_parquet(cfg.raw_dir / "rosters_weekly_2026.parquet",
                                 columns=["gsis_id", "full_name", "team", "position", "week"])
        roster["team"] = roster.team.map(normalize_team)
        roster["name"] = roster.full_name.map(normalize_name)
        key = ["week", "team", "position", "name"]
        roster = roster.rename(columns={"gsis_id": "player"})[key + ["player"]].drop_duplicates()
        roster = roster[~roster.duplicated(key, keep=False)]
        obs = weekly.observations(cfg, 2026, weekly.calendar(cfg.raw_dir, 2026))
        labels = roster.merge(obs[weekly.KEY + ["source", "score"]], on=weekly.KEY,
                              validate="m:1").set_index(key).to_dict("index")
        for r in batch.itertuples():
            saved = int(git("show", "-s", "--format=%ct", r.commit))
            if pd.Timestamp(saved, unit="s", tz="UTC") >= cuts[r.week][0]:
                raise ValueError("Late preset")
            payload = dict(EDITOR.findall(git("show", f"{r.commit}:docs/week_{r.week}.html"))).get(profile)
            doc = json.loads(payload) if payload else None
            status, pairs = plan(doc) if doc else ("missing", [])
            inactive = unknown = 0
            for i, j in pairs:
                p = doc["players"][i]
                label = labels.get((r.week, normalize_team(p["tm"]), p["pos"], normalize_name(p["n"])), {})
                inactive += int(label.get("source") == "inactive")
                unknown += int(label.get("source", "unknown") == "unknown")
            yield dict(profile=profile, week=r.week, status=status, plans=len(pairs),
                       inactive=inactive, unknown=unknown)


if __name__ == "__main__":
    print(pd.DataFrame(archive()).to_csv(index=False), end="")
