"""Advice that contradicts itself: the page's own recommendations, read against each other.

    python scripts/check_advice.py [days]

Offline and read-only: reads every refresh kept in ``results/<profile>/rec_log.parquet``
(the last ``days``, 7 by default) and prints, for each team:

- ``same page``: one refresh says to drop or bench a player that it also says
  to add or start;
- ``two answers``: one refresh's waiver moves name a defence or kicker but
  not the one its streaming table puts first for this week;
- ``reversal``: a refresh says to drop a player whom an earlier one, for the
  same week's games, said to add.

News between two refreshes can make a reversal right, so a hit is a lead to
check, not proof. Two moves that share a drop are alternatives, not a
contradiction. HANDOFF.md, "Keeping the code healthy".
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
#: Advice that costs the player his roster spot. A stream swaps a defence or kicker for another.
DROPS = ("move", "pickup", "stream")
KEY = ["season", "week", "team_id"]


def _has(v) -> bool:
    return v is not None and not pd.isna(v)


def _says(r) -> str:
    verb = "start" if r.kind == "lineup" else "add"
    less = f" {'over' if r.kind == 'lineup' else 'and drop'} {r.drop_name}" if _has(r.drop_id) else ""
    odds = "title odds" if r.kind == "move" and r.objective == "title" else "P(win)"
    gain = f" ({r.gain * 100:+.1f} {odds})" if _has(r.gain) else ""
    return f"{r.kind}: {verb} {r.add_name}{less}{gain}"


def _et(t: pd.Timestamp) -> str:
    return t.tz_convert("America/New_York").strftime("%b %d %H:%M ET")


def contradictions(log: pd.DataFrame) -> list[dict]:
    """One entry per player at odds on a team in a week, showing the latest case and how many refreshes had one."""
    if log.empty:
        return []
    log = log.assign(at=pd.to_datetime(log["logged_at"], utc=True, format="ISO8601"))
    found: dict[tuple, dict] = {}

    def note(kind: str, earlier, later, player: str, about: str | None = None) -> None:
        key = (kind, *(getattr(later, k) for k in KEY), about or later.drop_id)
        hit = found.setdefault(key, {"kind": kind, "week": int(later.week), "team": later.team,
                                     "mine": bool(later.mine), "player": player, "seen": set()})
        hit["seen"].add(later.at)
        hit.update(last=later.at, times=len(hit["seen"]), earlier=_says(earlier), later=_says(later),
                   earlier_at=earlier.at)

    for _k, team in log.sort_values("at", kind="stable").groupby(KEY):
        added: dict[str, object] = {}                        # player -> the latest refresh that said to add him
        for _at, run in team.groupby("at"):
            rows = list(run.itertuples())
            wanted = {r.add_id: r for r in rows if _has(r.add_id)}
            for r in rows:
                if not _has(r.drop_id):
                    continue
                if r.drop_id in wanted:
                    if r.kind in ("stream", "pickup") and wanted[r.drop_id].kind == "lineup":
                        continue                             # a better one still, on top of the lineup change
                    note("same page", wanted[r.drop_id], r, r.drop_name)
                elif r.kind in DROPS and r.drop_id in added:
                    note("reversal", added[r.drop_id], r, r.drop_name)
            for s in (r for r in rows if r.kind == "stream"):
                moves = [r for r in rows if r.kind == "move" and r.add_pos == s.add_pos]
                if moves and s.add_id not in {r.add_id for r in moves}:
                    note("two answers", s, max(moves, key=lambda r: r.gain), s.add_name, s.add_pos)
            added.update({r.add_id: r for r in rows if r.kind in DROPS and _has(r.add_id)})
    return sorted(found.values(), key=lambda h: (not h["mine"], h["kind"] != "same page", -h["last"].value))


def main(days: float = 7) -> int:
    since = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=days)
    for path in sorted((ROOT / "results").glob("*/rec_log.parquet")):
        log = pd.read_parquet(path)
        at = pd.to_datetime(log["logged_at"], utc=True, format="ISO8601")
        log = log[at >= since]
        hits = contradictions(log)
        newest = _et(at.max()) if len(at) else "never"
        print(f"{path.parent.name}: {log['logged_at'].nunique()} logged runs in {days:g} days, "
              f"newest {newest}, {len(hits)} at odds")
        for h in hits:
            print(f"  [{h['kind']}] week {h['week']}, {h['team']}{'' if h['mine'] else ' (viewing as)'}: {h['player']}\n"
                  f"      {_et(h['earlier_at'])}  {h['earlier']}\n"
                  f"      {_et(h['last'])}  {h['later']}  [{h['times']} refresh(es)]")
    return 0


if __name__ == "__main__":
    sys.exit(main(float(sys.argv[1]) if len(sys.argv) > 1 else 7))
