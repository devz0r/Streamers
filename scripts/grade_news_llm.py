"""Grade the news read by a language model against the injury tag and the phrase parser.

    python scripts/grade_news_llm.py [espn|yahoo ...]

Reads ``results/<profile>/news_llm_log.parquet`` (``data.news_llm``), and this
season's snap counts, weekly rosters and injury reports from nflverse. Only
readings made and answered before the player's own kickoff count, only for
games that are final, and "played" means an offensive snap: a player with no
snap and no documented absence is left out, not called absent. This week: what
every model was saying at kickoff, only where all read the same words (weeks
logged before fingerprints: the last run all were in), beside the platform's
tag. Tokens are counted once per question actually asked. Return times:
the first pregame reading, week ranges apart from season-over calls. The two
leagues share most players, so they are not independent samples. Counts only.
DECISIONS.md, "News reader grading corrected (week 15)".
"""

from __future__ import annotations

import logging
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def chance(a: int, b: int) -> float:
    """How often a split this uneven comes up between two equal readers."""
    n = a + b
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n) if n else 1.0


def main(argv: list[str]) -> int:
    logging.disable(logging.WARNING)
    import pandas as pd

    from streamer.config import get_config
    from streamer.data import news_llm
    from streamer.data.nflverse import _nflreadpy, load_schedules
    from streamer.roster.locked import kickoff_utc
    from streamer.teams import normalize_team

    base = get_config()
    season = int(base.raw["season"]["current"])
    nfl = _nflreadpy()
    out = news_llm.Outcomes(*(f(seasons=[season]).to_pandas() for f in
                              (nfl.load_snap_counts, nfl.load_rosters_weekly, nfl.load_injuries)))
    games = load_schedules(base)
    games = games[(games["season"] == season) & (games["game_type"] == "REG")]
    kicks = {(normalize_team(t), int(g.week)): kickoff_utc(g.gameday, g.gametime)
             for g in games.itertuples() for t in (g.home_team, g.away_team)}
    last = max(w for _t, w in out.finished)
    played = {k: True for k in out.on_field}

    spent = []
    for profile in argv or ["espn", "yahoo"]:
        cfg = base.for_profile(profile)
        path = cfg.results_dir / news_llm.LOG
        if not path.exists():
            print(f"{profile}: nothing logged yet")
            continue
        df = pd.read_parquet(path)
        df = df[df["season"] == season].copy()
        if "answered_at" in df:
            spent.append(df.dropna(subset=["answered_at"])[["model", "input_digest", "answered_at", "tokens_in",
                                                            "tokens_out"]])
        sl = cfg.results_dir / "skill_log.parquet"
        if sl.exists():
            ids = pd.read_parquet(sl, columns=["player_id", "nfl_id"]).dropna()
            m = dict(zip(ids["player_id"].astype(str), ids["nfl_id"].astype(str)))
            df["nfl_id"] = [n if n else m.get(str(p)) for n, p in zip(df["nfl_id"], df["player_id"])]
        before = news_llm.pregame(df, kicks, out.finished)
        print(f"{profile} {season}: {len(before)} of {len(df)} readings were before kickoff of a finished game")
        for w in sorted(before["week"].unique()):
            g = news_llm.grade_week(before, out, int(w))
            if not g or not g["players"]:
                continue
            n = g["players"]
            print(f"  plays in week {w}, {n} players ({g['ambiguous']} without snaps or a documented absence left "
                  f"out): injury tag right {g['tag']} ({g['tag'] / n:.0%}); "
                  + "; ".join(f"{m} {k} ({k / n:.0%})" for m, k in g["right"].items()))
            if "different_input" in g:
                print(f"    not compared: {g['different_input']} players whose readers had not all read the same "
                      f"words, {g['stand_in']} answered by a stand-in model")
            for (a, b), (i, j) in g["pairs"].items():
                print(f"    only {a} right {i}, only {b} right {j} (chance of so uneven a split: {chance(i, j):.0%})")
        for src, s in news_llm.grade(before, played, last).items():
            miss = "" if s["mean_miss_weeks"] is None else f", off by {s['mean_miss_weeks']:.1f} weeks on average"
            print(f"  return times, {'phrase parser' if src == 'parser' else src}: {s['ranges']} week ranges, "
                  f"{s['graded']} settled, {s['right']} right{miss}; {s['season_over']} season-over calls, "
                  f"{s['season_over_wrong']} played again")
        if "signing" in before:
            sg = before[before["signing"].eq(True)].sort_values("_at").drop_duplicates(["player_id", "model"])
            for m, first in sg.groupby("model"):
                later = [any((str(n), w) in out.on_field for w in range(int(wk), last + 1))
                         for n, wk in zip(first["nfl_id"], first["week"])]
                print(f"  signed veterans, {m}: {len(first)} players, {sum(later)} played by week {last}; roles "
                      f"{first['team_role'].value_counts().to_dict()}, reasons {first['why_available'].value_counts().to_dict()}")
    if spent:
        calls = pd.concat(spent).drop_duplicates(["model", "input_digest", "answered_at"])
        for m, c in calls.groupby("model"):
            print(f"asked {m} {len(c)} times since answers were timed: {c['tokens_in'].sum():,.0f} tokens in, "
                  f"{c['tokens_out'].sum():,.0f} out")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
