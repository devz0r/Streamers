"""Sanity checks on the recommendations, before they reach the page.

One rule for each kind of mistake caught by hand this season. A move,
pickup or plan that breaks one is held back (a drop option that breaks one
is taken off the card), and each is logged with the rule it broke in
``results/<profile>/sanity_log.parquet``; the page says how many were held
back. The rules look at what a recommendation is, not at the model's numbers,
so they hold whatever the simulation says:

- ``dropped a better player``: the drop's season value is more than
  :data:`BETTER_BY` a game above the add's, both skill players and the drop not hurt (the
  bye-week drop that read as free: a player on bye priced for this week alone);
- ``third quarterback``: the move leaves more quarterbacks than the league
  can start, plus one;
- ``add is out for the season`` / ``add is out``: a claim-now add who is out for
  good, or a lineup or pickup that starts a player who is out or on bye,
  except an IR stash, which is the point of one;
- ``add is not a free agent`` / ``drop is not yours``: the move cannot be made.

Not covered: a defence ranked differently on two tabs (the tabs read one
ranking) and injury tags that disagree across platforms (only the platform's
tag is read). DECISIONS.md, "Sanity checks on every recommendation".
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from ..config import Config
from ..league.model import OUT_STATUSES

log = logging.getLogger(__name__)

FILE = "sanity_log.parquet"
SKILL = ("QB", "RB", "WR", "TE")
#: A drop this many points a game above the add (season value) is a mistake, not a toss-up.
BETTER_BY = 4.0


def path(cfg: Config) -> Path:
    return cfg.results_dir / FILE


def _qb_room(snapshot) -> int:
    slots = snapshot.slots or {}
    return int(slots.get("QB", 0)) + int(slots.get("SUPERFLEX", 0)) + int(slots.get("OP", 0))


def move_problems(snapshot, add, drop, how: str = "") -> list[str]:
    """Why ``add`` for ``drop`` should not be shown (empty: nothing wrong)."""
    out: list[str] = []
    mine = {p.player_id: p for p in snapshot.my_team.roster}
    owned = {p.player_id for t in snapshot.teams for p in t.roster}
    if add.player_id in owned:
        out.append("add is not a free agent")
    if drop is not None and drop.player_id not in mine:
        out.append("drop is not yours")
    stash = how in ("ir-open", "ir-swap")
    if add.is_long_term_out and not stash:
        out.append("add is out for the season")
    if (drop is not None and add.position in SKILL and drop.position in SKILL
            and drop.status not in OUT_STATUSES and not drop.is_long_term_out
            and (drop.ros_value or 0.0) - (add.ros_value or 0.0) > BETTER_BY):
        out.append(f"dropped a better player ({drop.name} {drop.ros_value or 0:.1f} a game, "
                   f"{add.name} {add.ros_value or 0:.1f})")
    if add.position == "QB":
        qbs = sum(1 for p in mine.values() if p.position == "QB" and not p.in_ir_slot)
        if drop is not None and drop.position == "QB":
            qbs -= 1
        if qbs + 1 > _qb_room(snapshot) + 1:
            out.append("third quarterback")
    return out


def start_problems(player) -> list[str]:
    """Why a player should not be started this week."""
    return ["add is out"] if player.is_out else []


def apply(snapshot, report) -> list[dict]:
    """Hold back what breaks a rule (in place) and return what it held back,
    one dict per recommendation."""
    held: list[dict] = []

    def hold(kind: str, add, drop, why: list[str]) -> None:
        held.append({"kind": kind, "rule": "; ".join(why), "add_name": add.name, "add_id": str(add.player_id),
                     "drop_name": None if drop is None else drop.name,
                     "drop_id": None if drop is None else str(drop.player_id)})

    kept = []
    for m in getattr(report, "title_moves", None) or []:
        why = move_problems(snapshot, m.add, m.drop, m.how)
        if why:
            hold("move", m.add, m.drop, why)
            continue
        if m.drop_options:
            ok = []
            for q, v in m.drop_options:
                w = move_problems(snapshot, m.add, q, m.how)
                if w:
                    hold("move (drop option)", m.add, q, w)
                else:
                    ok.append((q, v))
            m.drop_options = ok
        kept.append(m)
    if getattr(report, "title_moves", None) is not None:
        report.title_moves = kept

    kept_p = []
    for o in getattr(report, "pickups", None) or []:
        why = start_problems(o.player) if o.cover is None else []
        why += move_problems(snapshot, o.player, o.drop)
        if why:
            hold("pickup", o.player, o.drop, why)
        else:
            kept_p.append(o)
    if getattr(report, "pickups", None) is not None:
        report.pickups = kept_p

    plans = []
    for pl in getattr(report, "plans", None) or []:
        bad = [(a, d, move_problems(snapshot, a, d)) for a, d in pl.moves]
        bad = [b for b in bad if b[2]]
        if bad:
            for a, d, why in bad:
                hold("plan", a, d, why)
        else:
            plans.append(pl)
    if getattr(report, "plans", None) is not None:
        report.plans = plans

    opt = getattr(report, "optimisation", None)
    if opt is not None:                                            # a lineup is logged, not held back
        for _slot, _benched, started in opt.changes or []:
            why = start_problems(started)
            if why:
                held.append({"kind": "lineup", "rule": "; ".join(why), "add_name": started.name,
                             "add_id": str(started.player_id), "drop_name": None, "drop_id": None})
    return held


def record(cfg: Config, snapshot, held: list[dict], now: datetime | None = None) -> int:
    """Append what was held back (a team's earlier run the same day is replaced)."""
    stamp = (now or datetime.now(UTC)).isoformat()
    team = snapshot.my_team
    base = {"season": int(snapshot.season), "week": int(snapshot.week), "team_id": str(team.team_id),
            "team": team.name, "logged_at": stamp}
    p = path(cfg)
    old = pd.read_parquet(p) if p.exists() else pd.DataFrame()
    if not old.empty:
        same = ((old["season"] == base["season"]) & (old["week"] == base["week"])
                & (old["team_id"] == base["team_id"]) & (old["logged_at"].astype(str).str[:10] == stamp[:10]))
        old = old[~same]
    new = pd.DataFrame([{**base, **h} for h in held])
    out = pd.concat([old, new], ignore_index=True) if not old.empty else new
    if out.empty:
        return 0
    p.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(p, index=False)
    return len(new)


def note(held: list[dict]) -> str:
    """One line for the page, or an empty string."""
    if not held:
        return ""
    shown = "; ".join(f"{h['add_name']}" + (f" for {h['drop_name']}" if h["drop_name"] else "") + f" ({h['rule']})"
                      for h in held[:3])
    more = f" and {len(held) - 3} more" if len(held) > 3 else ""
    return f"{len(held)} recommendation(s) held back by the sanity checks: {shown}{more}."
