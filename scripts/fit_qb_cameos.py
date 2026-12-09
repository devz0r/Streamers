"""Should a starting quarterback's cameo games count toward his projection?

    python scripts/fit_qb_cameos.py

Replays 2022-2025, weeks 3-18, through the production volume model
(``projections.player_table``). A quarterback's game is a start when he threw
the most passes for his team that week; any other appearance (a kneel-down,
mop-up, a few gadget snaps, relief) is a cameo. For each team-week's starter,
the projection is made twice: on his games as they are, and with his cameos
left out (his starts, at any team, are kept). Scored on the starters who had
at least one cameo among the games the model reads, against the fantasy
points he scored, by season. Adopted only if better overall and worse in at
most one season. DECISIONS.md, "Cameo games for a new starter".
"""

from __future__ import annotations

import logging
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.ERROR)


def main() -> int:
    from streamer.config import get_config
    from streamer.roster.projections import load_history, player_table
    from streamer.roster import comps
    from streamer.roster.qb_change import cameo_games, passing

    cfg = get_config().for_profile("espn")
    h = load_history(cfg)
    q = passing(cfg, 2025, years=5)
    lead = q.sort_values("attempts").groupby(["season", "week", "team"]).tail(1)
    long_games = int(cfg.raw["roster"].get("long_games", 17))
    rows = []
    for season in (2022, 2023, 2024, 2025):
        for week in range(3, 19):
            now = lead[(lead.season == season) & (lead.week == week)]
            if now.empty:
                continue
            starters = set(now.player_id)
            prior = h[(h.season < season) | ((h.season == season) & (h.week < week))]
            drop = cameo_games(q, starters, season, week, long_games)
            if drop.empty:
                continue
            hit = set(drop.player_id)
            base = player_table(h, season, week, cfg).set_index("player_id")["blend"]
            keep = ~prior.set_index(["player_id", "season", "week"]).index.isin(
                pd.MultiIndex.from_frame(drop[["player_id", "season", "week"]]))
            fixed = player_table(pd.concat([prior[keep], h[(h.season == season) & (h.week >= week)]]),
                                 season, week, cfg).set_index("player_id")["blend"]
            actual = h[(h.season == season) & (h.week == week)].set_index("player_id")["fantasy_points_ppr"]
            team = now.set_index("player_id")["team"]
            ids = {pid: (team[pid], "QB") for pid in hit if pid in team.index}
            dropped = pd.concat([prior[keep], h[(h.season == season) & (h.week >= week)]])
            c0 = comps.for_week(cfg, h, ids, season, week)
            c1 = comps.for_week(cfg, dropped, ids, season, week)
            for pid in hit:
                if pid in base.index and pid in fixed.index and pid in actual.index:
                    rows.append((season, week, pid, float(base[pid]), float(fixed[pid]), float(actual[pid]),
                                 int((drop.player_id == pid).sum()), c0.get(pid, np.nan), c1.get(pid, np.nan)))
        print(season, "done", len(rows), flush=True)
    r = pd.DataFrame(rows, columns=["season", "week", "player_id", "base", "fixed", "actual", "cameos",
                                    "comp0", "comp1"])
    out = Path(cfg.raw_dir) / "qb_cameos_replay.parquet"
    r.to_parquet(out)

    def score(d: pd.DataFrame) -> str:
        e0, e1 = d.base - d.actual, d.fixed - d.actual
        return (f"n={len(d):4d}  RMSE {np.sqrt((e0 ** 2).mean()):.3f} -> {np.sqrt((e1 ** 2).mean()):.3f}   "
                f"MAE {e0.abs().mean():.3f} -> {e1.abs().mean():.3f}   bias {e0.mean():+.2f} -> {e1.mean():+.2f}")

    print("\nStarters with a cameo in the window, projection before matchup scaling against points scored:")
    print("all      ", score(r))
    for s, d in r.groupby("season"):
        print(s, "    ", score(d))
    for lab, d in (("1 cameo", r[r.cameos == 1]), ("2+ cameos", r[r.cameos >= 2])):
        print(f"{lab:9s}", score(d))
    # With the comparisons blended in as production does (roster.comps.QB.weight).
    w = float(cfg.raw["roster"]["comps"]["QB"]["weight"])
    c = r.dropna(subset=["comp0", "comp1"])
    for lab, b, f in (("model only", c.comp0, c.comp0), ("model+comps", c.comp0, c.comp1)):
        d = c.assign(base=(1 - w) * c.base + w * c.comp0, fixed=(1 - w) * c.fixed + w * f)
        print(f"\nWith comparisons ({w:.0%}), cameos left out of the {lab}:")
        print("all      ", score(d))
        for s_, dd in d.groupby("season"):
            print(s_, "    ", score(dd))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
