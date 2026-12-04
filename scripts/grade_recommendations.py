"""Grade every recommendation the page made, on what happened.

    python scripts/grade_recommendations.py [espn|yahoo ...]

Reads ``results/<profile>/rec_log.parquet`` (``roster.rec_log``): for each
team, week and kind, the advice the page gave in its last run before the
players' kickoff. Prints, for your team and the other teams' views, hits
(the add or start outscored the player it replaced) and the average points
edge over 1 week, 3 weeks and the rest of the season, the big hits and
misses (10+ points either way), the stated chance of a hit against how
often it happened, and the five biggest hits and misses among waiver moves.
DECISIONS.md, "Every recommendation, graded".
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def main(argv: list[str]) -> int:
    logging.disable(logging.WARNING)
    from streamer.config import get_config
    from streamer.roster import rec_log

    for profile in argv or ["espn", "yahoo"]:
        cfg = get_config().for_profile(profile)
        g = rec_log.grade(cfg)
        if not g:
            print(f"{profile}: no recommendations logged yet")
            continue
        print(f"{profile} {g['season']}, graded through week {g['through_week']} ({g['rows']} recommendations)")
        for key, s in g["by"].items():
            bits = []
            for label in rec_log.HORIZONS:
                h = s.get(label)
                if h:
                    bits.append(f"{label}: {h['graded']} graded, hit {h['hit']:.0%}, edge {h['mean_edge']:+.1f}, "
                                f"big +{h['big_hits']}/-{h['big_misses']}")
            print(f"  {key} (n={s['n']}): " + ("; ".join(bits) if bits else "nothing played yet"))
        for kind, bands in g["calibration"].items():
            if bands:
                print(f"  stated chance of a hit, {kind}: " + "; ".join(
                    f"{b['band']} said {b['said']:.0%}, happened {b['happened']:.0%} (n={b['n']})" for b in bands))
        for label in ("biggest_hits", "biggest_misses"):
            for r in g.get(label, []):
                print(f"  {label.replace('_', ' ')[:-2]}: wk {r['week']} {r['team']}: add {r['add_name']} "
                      f"for {r['drop_name']} ({r['verdict']}, stated {r['gain'] * 100:+.1f}): "
                      f"{r['edge_3 weeks']:+.1f} pts over 3 weeks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
