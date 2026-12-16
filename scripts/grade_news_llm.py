"""Grade the news read by a language model against the phrase parser.

    python scripts/grade_news_llm.py [espn|yahoo ...]

Reads ``results/<profile>/news_llm_log.parquet`` (``data.news_llm``). Return
timelines: for each player, the first reading each source gave, against the
week he next played (``news_llm.grade``): how many players each covered with
a week range or a season-over call, how many of those are settled, how many
were right, and the average miss in weeks. This week: the model's "plays this
week" against whether he played, beside the platform's tag (questionable
counts as playing, out or doubtful as not). Counts only.
DECISIONS.md, "The news, read by a language model (shadow mode)".
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def main(argv: list[str]) -> int:
    logging.disable(logging.WARNING)
    import pandas as pd

    from streamer.config import get_config
    from streamer.data import news_llm
    from streamer.roster.projections import load_history

    for profile in argv or ["espn", "yahoo"]:
        cfg = get_config().for_profile(profile)
        path = cfg.results_dir / news_llm.LOG
        if not path.exists():
            print(f"{profile}: nothing logged yet")
            continue
        df = pd.read_parquet(path)
        season = int(df["season"].max())
        df = df[df["season"] == season].copy()
        sl = cfg.results_dir / "skill_log.parquet"
        if sl.exists():
            ids = pd.read_parquet(sl, columns=["player_id", "nfl_id"]).dropna()
            m = dict(zip(ids["player_id"].astype(str), ids["nfl_id"].astype(str)))
            df["nfl_id"] = [n if n else m.get(str(p)) for n, p in zip(df["nfl_id"], df["player_id"])]
        hist = load_history(cfg)
        hist = hist[hist["season"] == season]
        last = int(hist["week"].max()) - 1 if len(hist) else 0          # the newest week may still be under way
        played = {(str(r.player_id), int(r.week)): True for r in hist.itertuples()}
        g = news_llm.grade(df, played, last)
        print(f"{profile} {season}, games through week {last}")
        for src, s_ in g.items():
            label = "phrase parser" if src == "parser" else src
            miss = "" if s_["mean_miss_weeks"] is None else f", off by {s_['mean_miss_weeks']:.1f} weeks on average"
            print(f"  {label}: {s_['players']} players read, a timeline for {s_['covered']}; "
                  f"settled {s_['graded']}, right {s_['right']}{miss}")
        for m in [x for x in df["model"].dropna().unique()]:
            wk = df[df["model"] == m].sort_values("logged_at").drop_duplicates(["player_id", "week"], keep="last")
            wk = wk[wk["week"] <= last].dropna(subset=["nfl_id"])
            if len(wk):
                did = [played.get((n, int(w)), False) for n, w in zip(wk["nfl_id"], wk["week"])]
                said = wk["llm_plays"].isin(["yes", "likely"])
                tag = ~wk["status"].astype(str).str.upper().isin(["O", "OUT", "D", "DOUBTFUL", "IR", "INJURY_RESERVE", "PUP", "NA"])
                print(f"  plays this week, {m} ({len(wk)} player-weeks): model right "
                      f"{sum(a == b for a, b in zip(said, did))}, platform tag right {sum(a == b for a, b in zip(tag, did))}")
        # Signed veterans: what the reader says about why he was available and his role, against whether
        # he played in the weeks after (the signing history, scripts/build_signing_history.py, is the
        # long record this is meant to explain).
        if "signing" in df and df["signing"].fillna(False).astype(bool).any():
            sg = df[df["signing"].fillna(False).astype(bool)].sort_values("logged_at")
            for m in [x for x in sg["model"].dropna().unique()]:
                first = sg[sg["model"] == m].drop_duplicates(["player_id"], keep="first").dropna(subset=["nfl_id"])
                if first.empty:
                    continue
                later = [any(played.get((n, w), False) for w in range(int(wk) + 1, last + 1))
                         for n, wk in zip(first["nfl_id"], first["week"])]
                first = first.assign(later=later)
                print(f"  signed veterans, {m}: {len(first)} players, {first['later'].mean():.0%} played afterwards")
                for col in ("why_available", "team_role"):
                    for val, grp in first.groupby(col):
                        print(f"    {col} {val}: {len(grp)} players, {grp['later'].mean():.0%} played afterwards")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
