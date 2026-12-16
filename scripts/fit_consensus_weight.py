"""How much of a season value the FantasyPros consensus should get, per league, held out by week.

    python scripts/fit_consensus_weight.py [espn yahoo]

Runner-only (the consensus log never leaves it); prints aggregates only. For each league's own log
(``fantasypros.log_path``, legacy rows left out) and each logged week: our season value and the consensus's
order on our scale (``consensus.implied``), blended at weight w, scored two ways --
the week's points (what ``consensus.season_weight`` fits on) and the player's points a game over the rest of
the season after that week (two or more games). Each week is scored at the weight fitted on the other weeks
(leave one week out), beside ours alone, the prior and the weight the page uses today.
DECISIONS.md, "Consensus weight for season values, held out by week".
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
GRID = [i / 20 for i in range(21)]


def main(argv: list[str]) -> int:
    logging.disable(logging.WARNING)
    import numpy as np
    import pandas as pd

    from streamer.config import get_config
    from streamer.data import fantasypros as fp
    from streamer.roster.consensus import implied, season_weight
    from streamer.roster.projections import load_history

    base = get_config()
    history = load_history(base)
    pts = history[["player_id", "season", "week", "fantasy_points_ppr"]].rename(columns={"player_id": "nfl_id"})
    for prof in argv or ["espn", "yahoo"]:
        cfg = base.for_profile(prof)
        path = fp.log_path(cfg)
        if not path.exists():
            print(f"{prof}: no consensus log")
            continue
        c = pd.read_parquet(path).dropna(subset=["ecr_ros_pos_rank", "our_ros"])
        c = c[c.our_ros > 0]
        if "clean" in c:
            c = c[c["clean"].fillna(True).astype(bool)]
        if "legacy" in c:
            c = c[~c["legacy"].fillna(False).astype(bool)]
        c = c.assign(implied=implied(c, ["season", "week"])).reset_index(drop=True)
        last = int(pts.loc[pts.season == c.season.max(), "week"].max())
        # Targets: the week's points; points a game over the weeks after it.
        wk = c.merge(pts, on=["nfl_id", "season", "week"], how="inner")
        later = c[["nfl_id", "season", "week"]].merge(pts.rename(columns={"week": "w2"}), on=["nfl_id", "season"])
        later = later[later.w2 > later.week].groupby(["nfl_id", "season", "week"])["fantasy_points_ppr"].agg(["mean", "count"])
        ros = c.merge(later[later["count"] >= 2]["mean"].rename("y").reset_index(), on=["nfl_id", "season", "week"])
        wk = wk.rename(columns={"fantasy_points_ppr": "y"})
        today, n_today = season_weight(cfg, history)
        prior = float(fp.conf(cfg).get("season_weight_prior", 0.3))
        print(f"\n{prof}: log weeks {sorted(c.week.unique().tolist())}, games through week {last}; "
              f"weight today {today:.2f} (on {n_today} graded games), prior {prior:.2f}")
        # Games this season before the logged week: few games is where our model has the least to go on
        # (a rookie, a player back from a long absence), and where the outside view might deserve more.
        played = pts
        def games_before(d):
            g = d[["nfl_id", "season", "week"]].merge(played[["nfl_id", "season", "week"]].rename(columns={"week": "w0"}),
                                                     on=["nfl_id", "season"], how="left")
            n = g[g.w0 < g.week].groupby(["nfl_id", "season", "week"]).size().rename("n_before")
            return d.merge(n.reset_index(), on=["nfl_id", "season", "week"], how="left").fillna({"n_before": 0})
        wk, ros = games_before(wk), games_before(ros)
        sets = []
        for name, d in (("week's points", wk), ("rest-of-season points a game", ros)):
            sets.append((name, d))
            sets.append((f"{name}, players with 3 or fewer games this season", d[d.n_before <= 3]))
            sets.append((f"{name}, players with 4+ games", d[d.n_before > 3]))
        for name, d in sets:
            if d.empty or d.week.nunique() < 2:
                print(f"  {name}: too few weeks ({d.week.nunique()})")
                continue
            ours, theirs, y = (d[k].to_numpy(float) for k in ("our_ros", "implied", "y"))
            sq = {w: ((1 - w) * ours + w * theirs - y) ** 2 for w in GRID}
            weeks = d.week.to_numpy()
            fit_all = min(GRID, key=lambda w: sq[w].mean())
            rows, held = [], np.zeros(len(d))
            for w in sorted(set(weeks)):
                out = weeks == w
                fw = min(GRID, key=lambda g: sq[g][~out].mean())
                held[out] = sq[fw][out]
                rows.append((w, int(out.sum()), fw, sq[0.0][out].mean(), sq[fw][out].mean(),
                             sq[round(today * 20) / 20][out].mean()))
            print(f"  {name}: {len(d)} player-weeks; best weight in-sample {fit_all:.2f}")
            print(f"    {'week':>4} {'n':>5} {'held-out w':>10} {'ours MSE':>9} {'held-out':>9} {'today':>9}")
            for w, n, fw, a, b, t in rows:
                print(f"    {w:>4} {n:>5} {fw:>10.2f} {a:>9.2f} {b:>9.2f} {t:>9.2f}")
            better = sum(b < a for _w, _n, _f, a, b, _t in rows)
            print(f"    all: ours {sq[0.0].mean():.3f}, held-out {held.mean():.3f}, today's {sq[round(today * 20) / 20].mean():.3f}, "
                  f"prior {sq[round(prior * 20) / 20].mean():.3f}; held-out better than ours in {better} of {len(rows)} weeks")
            curve = "  ".join(f"{w:.2f}:{sq[w].mean():.2f}" for w in GRID[::2])
            print(f"    MSE by weight: {curve}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
