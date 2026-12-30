"""Waiver moves valued by what they do to P(win the title).

Three questions, each answered on the same simulated futures (so the
difference between two answers is the decision, not noise):

1. **Is he worth more than the player he replaces?** P(title) with "add X,
   drop Y" from now on, against the roster as it stands. Y's upside counts
   too: a drop gives up every future in which he would have mattered.
2. **Could you wait?** In every simulated future where X breaks out -- his
   visible level climbs past Y's and his own starting point -- you can put
   in a claim then. Whether you get him depends on how many other managers
   claim him too (the league's own pickup rate says how active it is) and
   whether your priority beats theirs.
3. **Is it worth your priority?** Claiming now sends you to the back of a
   rolling waiver order. The cost is the future contested claims you would
   then lose: the most valuable wait-and-claim among the other free agents,
   priced at your current rank against last place.

A claim is recommended only when adding now beats waiting by more than the
priority it burns. "Worth adding, not worth priority" is said out loud: the
player is an upgrade, but the simulation expects you could still land him
when it matters.

**IR stashes.** A free agent on a reserve list (IR, PUP, suspended) costs no
roster spot while he sits in an empty IR slot. The best of them are priced
like any pickup -- the simulation already draws whether and when he comes
back (fitted on 2022-2025) -- with the IR slot as his way onto the roster:
an open slot (your least valuable player goes the week he returns, when he
needs a bench spot), the slot of a player already there (who is dropped),
or a bench spot like anyone else. Waiting means claiming him when he is
back, against the rivals who want him then.
"""

from __future__ import annotations

import json
import math
import zlib
from dataclasses import dataclass, field
from math import comb
from pathlib import Path

import numpy as np

from ..config import Config
from ..league.model import (
    IR_ELIGIBLE_STATUSES,
    LONG_TERM_OUT_STATUSES,
    OUT_STATUSES,
    LeagueSnapshot,
    PlayerRow,
    position_limits,
)
from .dropped import best_free, in_time
from .final_week import is_final, over_wire
from .season import SeasonModel, replacement_levels
from .waivers import MIN_KEEP, handcuffs

SKILL = ("QB", "RB", "WR", "TE")
#: Streamed each week: in spoiler mode only this week's counts (``_my_scores``).
STREAMED = ("K", "DST", "D/ST")

#: A breakout, for the wait-and-claim option: his visible level beats the
#: player he would replace by this much and has risen this much from today.
BREAKOUT_MARGIN = 2.0
#: Title-odds gains below this (in probability) are not worth a transaction.
MIN_GAIN = 0.002
#: A claim on a veteran priced as a signing (``PlayerRow.signing_odds``) needs a
#: clearer edge: his price rests on a thin history (a few hundred signings) that
#: the simulation's own noise does not measure. Judgment, not fitted: one point
#: of title odds. Below it the move is a lean. Joe Mixon (practice squad) was
#: a "claim now" at +0.3 over the Buccaneers' D/ST.
SIGNING_MIN_GAIN = 0.01


def claim_bar(add, noise: float) -> float:
    """The edge a move needs to be a claim: past the simulation's noise, and
    for a signing past :data:`SIGNING_MIN_GAIN` as well."""
    return max(MIN_GAIN, 2.0 * noise, SIGNING_MIN_GAIN if getattr(add, "signing_odds", None) is not None else 0.0)
#: The most a rival landing one breakout has been seen to cost (0.1 points
#: of title odds in the ESPN league at week 4), with room to spare: a move
#: further short than this on its own merits is not priced for blocking.
BLOCK_ALLOWANCE = 0.003
#: Blocking is named on a card only when it is worth at least this much:
#: smaller values sit inside the simulation's noise.
BLOCK_NOTE = 0.003
#: Two choices are a toss-up when the gap between them in title odds is
#: inside this many paired standard errors of the simulation: it cannot tell
#: them apart, so both are shown with their odds and the manager picks.
TOSS_UP_SE = 2.0
#: The moves shown are chosen on one simulation and priced again on a
#: second, independent one, and shown and judged on that. Picking the best
#: of twenty-odd noisy estimates picks the luckiest: with every move truly
#: worth nothing, the top one reads about two standard errors up. The second
#: run only prices the choice the first made -- it does not re-rank or drop
#: (that would pick its favourable noise in turn). DECISIONS.md, "The best
#: of many is the luckiest".
#: Offset to the confirming simulation's seed.
CONFIRM_SEED = 7919
#: Upside plays priced on purpose, of each kind (handcuffs, rookies, rising roles).
UPSIDE_EACH = 3
#: Each upside class takes its best few *at each position* (a backup
#: quarterback's value is always the highest, and 60 of 71 rookie slots and 72
#: of 76 role-growing slots went to quarterbacks in 2022-2025). With these
#: and the larger value quotas below, 64% of waiver breakouts were priced the
#: week before, up from 48%; DECISIONS.md, "Breakout audit".
UPSIDE_BY_POS = {"RB": 2, "WR": 2, "TE": 2, "QB": 1}
#: Backups starting now because the man ahead of them is out, per position.
STEPPING_EACH = 2
#: Free agents on a reserve list priced as IR stashes, best season value first.
STASH_EACH = 6
#: Free-agent defences and kickers priced for their playoff weeks, per position.
UNITS_EACH = {"DST": 3, "K": 2}


@dataclass
class BlockedRival:
    """One rival a block hurts this week."""

    team: str
    why: str                 # "your opponent" / how his game moves your odds
    p_adds: float            # chance he would add the player this week if you do not
    marginal: float          # your title odds lost if he gets him, over his next-best pickup
    win_with: float          # his chance to win this week's game with him
    win_without: float       # and without him (as he stands)


@dataclass
class Block:
    """Holding a free agent this week so a rival whose game matters to you
    cannot start him. ``value``: title odds the block is worth (each rival's
    chance of adding him, times what his getting him costs you over his
    next-best pickup); ``own``: what holding him does on your roster, after
    the drop; ``net`` the two together, with the paired simulation noise."""

    add: PlayerRow
    drop: PlayerRow | None
    rivals: list[BlockedRival]
    value: float
    own: float
    noise: float
    value_noise: float = 0.0

    @property
    def net(self) -> float:
        return self.value + self.own


@dataclass
class TitleMove:
    add: PlayerRow
    drop: PlayerRow
    p_now: float              # P(title) adding him now
    p_wait: float             # P(title) waiting, claiming on a breakout
    p_base: float             # P(title) standing pat
    priority_cost: float      # P(title) lost on future claims by spending priority now
    verdict: str              # "claim", "lean", "wait"
    reasons: list[str] = field(default_factory=list)
    #: Simulation noise on the claim-now edge (paired standard error).
    noise: float = 0.0
    #: P(title) if he stayed on the wire all season (nobody claims him) --
    #: ``p_base`` is standing pat with rivals free to claim his breakout.
    p_free: float = 0.0
    #: Share of seasons a rival lands him if you pass, and who most often.
    rival_share: float = 0.0
    rival_name: str = ""
    #: P(make the playoffs) now and adding him now (same seasons as the title).
    po_base: float = 0.0
    po_now: float = 0.0
    #: When the drop is a toss-up: every drop the simulation cannot tell
    #: from the best, with P(title) adding him now, best first ("drop A or B").
    drop_options: list[tuple[PlayerRow, float]] = field(default_factory=list)
    #: How he joins the roster: "" (a bench spot, ``drop`` goes now),
    #: "ir-open" (an empty IR slot; ``drop`` goes when he returns) or
    #: "ir-swap" (``drop``'s IR slot; ``drop`` goes now, ``later`` when he returns).
    how: str = ""
    later: PlayerRow | None = None
    #: The move made in this week's lineup simulation (``lineup.Checked``;
    #: ``matchup.check_title_moves``); None: not simulated this week.
    week: object | None = None

    @property
    def block_value(self) -> float:
        """Title odds you lose when a rival, not the wire, keeps him."""
        return self.p_free - self.p_base

    @property
    def gain_now(self) -> float:
        return self.p_now - self.p_base

    @property
    def watch(self) -> bool:
        """Not worth a move: adding him now loses title odds and waiting to
        claim him on a breakout gains none -- one to keep an eye on."""
        return self.verdict == "wait" and self.gain_now <= 0 and (self.p_wait - self.p_base) < MIN_GAIN

    @property
    def net(self) -> float:
        return self.p_now - max(self.p_wait, self.p_base) - self.priority_cost


#: Of the active managers, the share who claim any one breakout, by position.
#: Fitted on 2,000 real Sleeper leagues, 2022-2025 (scripts/fit_breakout_chase.py,
#: DECISIONS.md "How hard managers chase a breakout"): a player on no roster
#: who scored 20+ from under 8 a game, with two or more earlier games, was on a
#: roster the next week 50% of the time at back, 44% at receiver, 30% at tight
#: end and 9% at quarterback -- so one claim at most, not the 2-3 that the old
#: assumption (0.35 at every position) drew. Held out by season, better in 3 or
#: 4 of 4 at each position. ``CLAIM_INTEREST`` is every position together.
CLAIM_INTEREST = 0.07
CLAIM_INTEREST_BY_POS = {"QB": 0.01, "RB": 0.12, "WR": 0.09, "TE": 0.06}

#: Positions whose drops can go to a rival: a defence or kicker too, when it
#: beats what a team streams from the wire (DECISIONS.md, "A dropped player's
#: next team").
DROP_TO_RIVAL = ("QB", "RB", "WR", "TE", "K", "DST")


def drop_claim_multi(cfg: Config, position: str) -> list[float] | None:
    """Coefficients (intercept, owned, starter, healthy, both) of the chance
    another team takes a dropped skill player within a week, from
    ``roster.drop_claims_multi`` (scripts/fit_drop_claims.py); None where
    there is no fit."""
    conf = ((cfg.raw.get("roster") or {}).get("drop_claims_multi")) or {}
    v = conf.get(position)
    return [float(x) for x in v] if v else None


def producing_like_a_starter(snapshot: LeagueSnapshot, p: PlayerRow) -> bool:
    """Is his season value inside the league's starting spots at his position
    (teams times the spots, a flex counted half, among every player rostered
    or not) -- the archive's "ranked inside the starting spots"."""
    slots = snapshot.starting_slots
    n = float(slots.get(p.position, 0))
    if p.position == "QB":
        n += slots.get("SUPERFLEX", 0) + slots.get("OP", 0)
    if p.position in ("RB", "WR"):
        n += 0.5 * slots.get("FLEX", 0)
    if p.position == "TE":
        n += 0.25 * slots.get("FLEX", 0)
    spots = max(n, 1.0) * max(len(snapshot.teams), 1)
    pool = [q for t in snapshot.teams for q in t.roster] + list(snapshot.free_agents)
    better = sum(1 for q in pool if q.position == p.position and q.player_id != p.player_id
                 and float(q.ros_value or 0.0) > float(p.ros_value or 0.0))
    return better + 1 <= spots


def drop_claim_fit(cfg: Config, position: str) -> tuple[float, float] | None:
    """(a, b): the chance another team takes a dropped player within a week,
    ``1 / (1 + exp(-(a + b * owned)))`` with ``owned`` his platform-wide share
    rostered (0-1), from ``roster.drop_claims`` (scripts/fit_drop_claims.py);
    None where there is no fit."""
    conf = ((cfg.raw.get("roster") or {}).get("drop_claims")) or {}
    v = conf.get("DEF" if position == "DST" else position)
    return (float(v[0]), float(v[1])) if v else None


#: Free agents per rival screened as blocks (by what each adds to his lineup
#: this week), the least he must gain (points) to be worth one, and the least
#: a game must move your title odds for its other side to count as a rival.
BLOCKS_EACH = 3
BLOCK_MIN_GAIN = 1.0
BLOCK_MIN_SWING = 0.005

#: Pickups a team-week by phase, for teams that made the playoffs and teams
#: that did not, on 1,865 real Sleeper leagues (scripts/playoff_activity.py,
#: DECISIONS.md "Live rivals"): early in the season, the last three
#: regular-season weeks, and the playoff weeks. A rival's claim rate is
#: scaled by his phase's rate over the early-season league average, his
#: group set by whether he makes the playoffs in each simulated season.
PICKUPS_BY_PHASE = {"early": (1.45, 1.27), "late": (1.18, 0.80), "playoffs": (0.85, 0.21)}


#: Chance a rival puts in a claim this week for a free agent who would start
#: for him / who is in the news (starting for an injured lead: on every
#: waiver list) / otherwise, before scaling by how active that manager is.
#: Assumptions (used only where a league has no fit in claim_odds.json,
#: :func:`pickup_fit`), like :data:`CLAIM_INTEREST` -- failed claims are never
#: published -- set so a pickup who would start for half an active league
#: draws two or three claims, and a backup quarterback almost none.
CLAIM_IF_STARTS = 0.5
CLAIM_IF_NEWS = 0.25
CLAIM_OTHERWISE = 0.05


#: A manager claims a player to start him only when he is a clear upgrade:
#: this many points a game over the man he would replace. (Jacoby Brissett
#: at 17.0 against Jalen Hurts at 16.9 is not a claim anyone puts in.)
NEED_MARGIN = 1.5


CLAIM_ODDS_PATH = Path(__file__).with_name("claim_odds.json")


def pickup_fit(profile: str) -> dict | None:
    """This league's fitted chance a rival picks up an unowned player within
    a week (scripts/fit_claim_odds.py), or None before there is one: then
    the claim-interest guesses above stand in."""
    try:
        return json.loads(CLAIM_ODDS_PATH.read_text(encoding="utf-8"))["leagues"].get(profile)
    except (OSError, ValueError, KeyError):
        return None


def would_start(x: PlayerRow, roster: list[PlayerRow], slots: dict[str, int]) -> bool:
    """Would he clearly upgrade this roster's lineup -- this week, or on
    season value? Compared with the team's n-th best at his position, n
    being its slots there plus the flex for backs and receivers, by
    :data:`NEED_MARGIN`."""
    n = int(slots.get(x.position, 0)) + (1 if x.position in ("RB", "WR", "TE") and slots.get("FLEX") else 0)
    if n <= 0:
        return False
    mates = [p for p in roster if p.position == x.position and not p.in_ir_slot and p.player_id != x.player_id]
    for value in (lambda p: float(p.projection or 0.0), lambda p: float(p.ros_value or 0.0)):
        vals = sorted((value(p) for p in mates), reverse=True)
        if len(vals) < n or value(x) >= vals[n - 1] + NEED_MARGIN:
            return True
    return False


def league_activity(snapshot: LeagueSnapshot, position: str | None = None) -> float:
    """Chance a given rival claims a breakout: the share of teams that have
    made at least one pickup a week so far (clipped to 0.3-0.9), times the
    claim rate at his position (:data:`CLAIM_INTEREST_BY_POS`, else
    :data:`CLAIM_INTEREST`)."""
    rate = CLAIM_INTEREST_BY_POS.get(position, CLAIM_INTEREST) if position else CLAIM_INTEREST
    weeks = max(int(snapshot.week) - 1, 1)
    teams = snapshot.teams
    if not teams or all(t.acquisitions is None for t in teams):
        return 0.6 * rate
    active = sum(1 for t in teams if (t.acquisitions or 0) >= weeks)
    return float(np.clip(active / len(teams), 0.3, 0.9)) * rate


def p_win_claim(rank: int, n_teams: int, activity: float) -> float:
    """Chance your claim beats every other claimant for a breakout.

    Each other team claims with probability ``activity``; claimants hold
    random places in the order; you win if all of them rank behind you."""
    others = n_teams - 1
    worse = n_teams - rank                       # teams behind you
    total = 0.0
    for m in range(others + 1):
        p_m = comb(others, m) * activity ** m * (1 - activity) ** (others - m)
        win = comb(worse, m) / comb(others, m) if m <= worse else 0.0
        total += p_m * win
    return total


def ir_capacity(snapshot: LeagueSnapshot) -> int:
    """IR slots on each roster: as the league's settings state them, else the
    most any team has filled (a floor on the real number)."""
    stated = (snapshot.rules or {}).get("ir_slots")
    if stated is not None:
        return int(stated)
    return max((sum(1 for p in t.roster if p.in_ir_slot) for t in snapshot.teams), default=0)


def move_text(m: TitleMove, options: list[tuple[PlayerRow, float]] | None = None) -> str:
    """What the move asks of your roster: "drop Pitts", or for a stash, which
    IR slot he takes and who goes when he is back."""
    how, then = getattr(m, "how", ""), getattr(m, "later", None)
    later = f"; when he is back, drop {then.name}" if then is not None else ""
    if how == "ir-open":
        return f"stash in your open IR slot; when he is back, drop {m.drop.name}"
    if how == "ir-swap":
        return f"stash in {m.drop.name}'s IR slot (drop {m.drop.name}){later}"
    return f"drop {drop_choice(m.drop, options if options is not None else getattr(m, 'drop_options', None))}"


def toss_ups(options: list[tuple[PlayerRow, np.ndarray]],
             market=lambda p: 0.0, floor: float | None = None, worth=None) -> list[tuple[PlayerRow, float]]:
    """Of several choices priced on the same simulated seasons (per-season
    title wins), the best and every one the simulation cannot tell from it:
    (player, P(title)). A gap inside ``TOSS_UP_SE`` paired standard errors is
    noise, so the order among them is not read from it: the player worth
    least -- the higher of our season value and the market's -- comes first,
    the one to cut, since the others still start or can be traded. (Sione
    Vaki, 2.2 a game, was listed behind Emeka Egbuka, 9.9, on a 0.2-point
    gap the simulation could not tell from noise.)

    Two defences (or kickers) go by the simulation instead: what is left to
    play is a week or two of known matchups, which the odds count and a
    season value does not.

    ``floor``: P(title) standing pat. A drop priced below it is never
    offered beside the best -- being inside the noise of the best does not
    make a move that lowers your odds a fair alternative to it. ``worth``:
    what a player is worth keeping for, when that is not a season value (in
    the last week, this week's points over the wire: :func:`over_wire`)."""
    if not options:
        return []
    best_q, best_w = max(options, key=lambda t: float(t[1].mean()))
    out = []
    for q, w in options:
        diff = best_w - w
        se = float(diff.std()) / np.sqrt(len(diff))
        if float(diff.mean()) <= TOSS_UP_SE * se and (q is best_q or floor is None or float(w.mean()) >= floor):
            out.append((q, float(w.mean())))
    if worth is None:
        worth = lambda q: max(float(market(q) or 0.0), float(q.ros_value or 0.0))  # noqa: E731
    out.sort(key=lambda t: (worth(t[0]), -t[1]))
    for pos in ("DST", "K"):
        at = [i for i, (q, _v) in enumerate(out) if q.position == pos]
        for i, t in zip(at, sorted((out[i] for i in at), key=lambda t: -t[1])):
            out[i] = t
    return out


def drop_choice(drop: PlayerRow, options: list[tuple[PlayerRow, float]] | None, shown: int = 3) -> str:
    """"Pitts" -- or, for a toss-up, "Worthy (4.6%) or Pitts (4.3%)": the
    drops the simulation cannot separate, with the title odds each way (the
    first ``shown``; the card lists the rest)."""
    if not options or len(options) < 2:
        return drop.name
    text = " or ".join(f"{q.name} ({v:.1%})" for q, v in options[:shown])
    if len(options) > shown:
        text += f" (+{len(options) - shown} more)"
    return text


def toss_up_text(options: list[tuple[PlayerRow, float]], market, final: bool = False) -> str:
    """The drops the simulation cannot separate, each with your title odds if
    he is the one to go -- not a rating of him -- and his season value as we
    and the market see it (``final``: the last week, when only this week's
    projection counts)."""
    def one(q: PlayerRow, v: float) -> str:
        if final:
            return f"{q.name} (title {v:.1%} if he goes; {q.week_value:.1f} projected this week)"
        ours, theirs = float(q.ros_value or 0.0), float(market(q))
        seen = (f"we and the market see {ours:.1f} a game" if abs(theirs - ours) < 0.05
                else f"we see {ours:.1f} a game, the market {theirs:.1f}")
        return f"{q.name} (title {v:.1%} if he goes; {seen})"
    return ("which to drop is a toss-up the simulation cannot separate, so it is your call: "
            + "; ".join(one(q, v) for q, v in options))


def _droppable(roster: list[PlayerRow], add: PlayerRow, worth: dict[str, float] | None = None,
               limits: dict[str, int] | None = None) -> list[PlayerRow]:
    """Who could go for ``add``, cheapest first: by what each is worth to your
    title (:meth:`TitleEngine.worth`) when known, else by season value plus
    how far it could move. ``limits`` (the league's most at a position,
    :func:`position_limits`): when adding him would put you over his
    position's, only a player at that position can make room."""
    counts: dict[str, int] = {}
    for p in roster:
        counts[p.position] = counts.get(p.position, 0) + 1
    active = sum(1 for p in roster if p.position == add.position and not p.in_ir_slot)
    full = bool(limits) and add.position in limits and active + 1 > int(limits[add.position])
    out = []
    for p in roster:
        if p.in_ir_slot:
            continue
        if full and p.position != add.position:
            continue
        if p.position != add.position and counts.get(p.position, 0) - 1 < MIN_KEEP.get(p.position, 0):
            continue
        out.append(p)

    def upside(p: PlayerRow) -> float:
        return float(p.ros_value or 0.0) + float(p.ros_sd or 0.0)

    if worth:
        return sorted(out, key=lambda p: (worth.get(p.player_id, 0.0), upside(p)))
    return sorted(out, key=upside)


def drop_limits(snapshot: LeagueSnapshot) -> dict[str, int]:
    """The league's most at each position (:func:`position_limits`), with
    quarterbacks capped at the ones you can start plus one, as the sanity
    check does: a quarterback added beyond that must replace a quarterback,
    so the drop chosen is never one the check then holds back (Anthony
    Richardson for Ty Johnson, with Stafford and Darnold kept, vanished from
    the waiver list while its plan still counted it)."""
    from .sanity import _qb_room

    out = dict(position_limits(snapshot) or {})
    room = _qb_room(snapshot)
    if room > 0:
        out["QB"] = min(int(out.get("QB", room + 1)), room + 1)
    return out


def drop_candidates(roster: list[PlayerRow], add: PlayerRow, n: int,
                    worth: dict[str, float] | None = None, limits: dict[str, int] | None = None) -> list[PlayerRow]:
    """The ``n`` drops worth pricing for ``add``: the cheapest to your title,
    and always the cheapest at his own position -- the one he replaces, whose
    loss he covers. For a defence or kicker, every one you hold is priced
    too, past ``n``: with him for one week and the other for the next, the
    cheapest to lose alone need not be the one to lose for him."""
    pool = _droppable(roster, add, worth, limits)
    picks = pool[:n]
    same = next((p for p in pool if p.position == add.position), None)
    if worth and same is not None and same not in picks and n > 1:
        picks = picks[: n - 1] + [same]
    if add.position in ("DST", "K") and n > 1:
        picks = picks + [p for p in pool if p.position == add.position and p not in picks]
    return picks


class TitleEngine:
    def __init__(self, snapshot: LeagueSnapshot, cfg: Config, n_sims: int = 6000,
                 candidates: int = 20, drops: int = 4, seed: int = 29,
                 extra: list[PlayerRow] | None = None, model: SeasonModel | None = None,
                 confirm: bool = True, confirm_sims: int | None = None):
        """``extra``: free agents to simulate as well, so moves involving them
        can be priced (:meth:`value_now`) -- this week's pickups -- without
        joining the waiver candidates. ``model``: a season simulation already
        run for this league (another team's view of it): reused as is, seen
        from this snapshot's team, and only the free agents it simulated are
        priced. ``confirm``: re-price the shortlisted moves on an independent
        simulation (:meth:`confirmation`) before they are judged; off for a
        reused simulation, a view of another team. ``confirm_sims``: seasons
        for that check (default ``n_sims``): it is what every number shown
        comes from, so it is worth more seasons than the screen."""
        self.snapshot, self.cfg = snapshot, cfg
        self._args = {"n_sims": n_sims, "candidates": candidates, "drops": drops, "extra": extra}
        self.confirm = confirm and model is None
        self._confirm_sims = confirm_sims
        self._check: TitleEngine | None = None
        me = snapshot.my_team
        self.me = me
        #: The league's last week: only this week's points count.
        self.final = is_final(snapshot)
        pool = [p for p in snapshot.free_agents
                if p.position in SKILL and not p.is_long_term_out and p.team and p.ros_value is not None]
        # Best free agents per position by their upside (per-game value plus
        # how far it could move), so backup quarterbacks cannot crowd out the
        # backs and receivers who usually matter.
        quota = {"RB": 10, "WR": 15, "QB": 3, "TE": 10}
        self.candidates = []
        for pos, n in quota.items():
            at = sorted((p for p in pool if p.position == pos),
                        key=lambda p: -(p.week_value if self.final
                                        else float(p.ros_value or 0.0) + float(p.ros_sd or 0.0)))
            self.candidates.extend(at[:max(1, round(n * candidates / 20))])
        self.upside = self._upside_candidates(snapshot, pool)
        have = {p.player_id for p in self.candidates}
        self.candidates.extend(p for p in pool if p.player_id in self.upside and p.player_id not in have)
        # IR stashes: the best free agents on a reserve list, when the league
        # has IR slots. They join the candidates; ``_options`` prices the slot.
        self.ir_slots = ir_capacity(snapshot)
        self.ir_open = max(self.ir_slots - sum(1 for p in me.roster if p.in_ir_slot), 0)
        stash = sorted((p for p in snapshot.free_agents
                        if p.position in SKILL and p.status in LONG_TERM_OUT_STATUSES and p.team
                        and not p.unsigned and p.ros_value is not None),
                       key=lambda p: -float(p.ros_value or 0.0)) if self.ir_slots and not self.final else []
        self.stash = {p.player_id for p in stash[:STASH_EACH]}
        self.candidates.extend(p for p in stash[:STASH_EACH])
        # Defences and kickers for the playoff weeks: streamed week to week,
        # but one with soft opponents in the playoffs can be worth a bench
        # spot now. The best few by their level over those weeks.
        self.week_weights: dict[int, float] = {}
        self.playoff_units = self._playoff_units(snapshot)
        self.candidates.extend(self.playoff_units)
        self.n_drops = drops
        # Blocks: free agents who would most lift a rival's lineup this week.
        self._block_pool = self._block_candidates(snapshot)
        have = {p.player_id for p in self.candidates}
        also = [p for p in extra or [] if p.player_id not in have]
        have |= {p.player_id for p in also}
        also += [p for by in self._block_pool.values() for p, _g in by
                 if p.player_id not in have and not have.add(p.player_id)]
        if model is not None:
            import copy

            self.model = copy.copy(model)            # shares the simulated seasons, read-only
            self.model.snapshot, self.model.teams = snapshot, snapshot.teams
            have = self.model.pid
            self.candidates = [p for p in self.candidates if p.player_id in have]
            self.playoff_units = [p for p in self.playoff_units if p.player_id in have]
            self._block_pool = {t: [(p, g) for p, g in by if p.player_id in have]
                                for t, by in self._block_pool.items()}
        else:
            self.model = SeasonModel(snapshot, cfg, n_sims=n_sims, seed=seed, extra_players=self.candidates + also)
        self.mine = self.model.team_index[me.team_id]
        base_odds = self.model.odds()
        self.base_playoffs = float(base_odds.p_playoffs[self.mine])
        # Out of the playoffs in every simulated season, with games left: title
        # odds are zero whatever the move, so moves are priced on what is left
        # to play for -- the games left, a defence or kicker counting only this
        # week (DECISIONS.md, "Spoiler mode").
        left = sum(1 for _w, a, b in self.model.schedule if me.team_id in (a, b))
        self.objective = "wins" if self.base_playoffs <= 0.0 and left > 0 else "title"
        self._games_left = left + (len({w for w, _a, _b in self.model.schedule}) if self.model.median else 0)
        self._wins_now = float(me.wins + 0.5 * me.ties)
        # Your roster as it stands, scored as every move is (``_my_scores``: a
        # locked bench player is no help this week, an empty slot is not
        # streamed for free), so a move is priced against like for like.
        self._my_base = self._my_scores([p.player_id for p in me.roster])
        self._my_base.setflags(write=False)
        if self.objective == "wins":
            self.base_won = self._left_wins(None)
        else:
            self.base_won = (self.model.champion(override={me.team_id: self._my_base}) == self.mine).astype(float)
        self.base = float(self.base_won.mean())
        if self.base_playoffs > 0.0:
            try:
                self.week_weights = self.model.week_values(me.team_id)
            except Exception:  # noqa: BLE001 - the flat average still ranks them
                self.week_weights = {}
            weeks = self._playoff_weeks(snapshot)
            if self.playoff_units and any(self.week_weights.get(k, 0.0) > 0 for k in weeks):
                kept = {u.player_id for u in self._rank_units(self.playoff_units, weeks, self.week_weights,
                                                         int(snapshot.week))}
                gone = {u.player_id for u in self.playoff_units} - kept
                self.candidates = [p for p in self.candidates if p.player_id not in gone]
                self.playoff_units = [u for u in self.playoff_units if u.player_id in kept]
        if not self._hold_units_now(snapshot, cfg, self.base_playoffs):
            gone = {u.player_id for u in self.playoff_units}
            self.candidates = [p for p in self.candidates if p.player_id not in gone]
            self.playoff_units = []
        self.n_teams = len(snapshot.teams)
        self.rank = int(me.waiver_rank or self.n_teams)
        self.activity = league_activity(snapshot)
        rules = snapshot.rules or {}
        # Only a rolling list charges for a claim (you go to the back); an
        # order reset by standings each week, or FAAB, does not.
        self.priority_waivers = (rules.get("waiver", "priority") == "priority"
                                 and rules.get("waiver_order", "rolling") == "rolling")
        # One set of claim-success draws for every candidate: common random
        # numbers, so candidates differ by who they are, not by luck.
        self.u = np.random.default_rng(seed + 1).random(n_sims)
        # Waiver order for every team (1 = first claim); unknown ranks go last.
        self.ranks = np.array([int(t.waiver_rank) if t.waiver_rank else self.n_teams
                               for t in snapshot.teams], float)
        self.ranks[self.mine] = self.rank
        self._seed = seed
        self._claimant_cache: dict[str, np.ndarray] = {}
        self._live = self._liveness()
        self._worth: dict[str, np.ndarray] | None = None
        self._stand_pat_cache: dict[tuple[str, str], np.ndarray] = {}
        self._repl: dict[str, float] | None = None
        #: Player id -> what the market sees him worth (perception); set by
        #: the caller. Used to keep tradeable players when drops tie.
        self.market: dict[str, float] = {}

    def market_value(self, p: PlayerRow) -> float:
        return float(self.market.get(p.player_id, p.ros_value or 0.0))

    def _keep_for(self):
        """What a drop is worth keeping for in the last week; None before it (his season value)."""
        return (lambda q: over_wire(self.snapshot, q)) if self.final else None

    def _liveness(self) -> dict[str, np.ndarray]:
        """Phase -> (teams, sims) multiplier on each rival's claim rate: a
        team that misses the playoffs in a season goes quiet late and all but
        stops in the playoff weeks; one still playing keeps claiming."""
        try:
            sc = self.model._scores(None)
            wins, pts, _r = self.model._regular_season(sc)
            made = self.model._playoffs(sc, wins, pts)[0]
        except Exception:  # noqa: BLE001 - every rival alike, as before
            return {}
        share = min(self.model.playoff_teams, self.n_teams) / max(self.n_teams, 1)
        base = share * PICKUPS_BY_PHASE["early"][0] + (1 - share) * PICKUPS_BY_PHASE["early"][1]
        return {ph: np.where(made, a, b) / base for ph, (a, b) in PICKUPS_BY_PHASE.items()}

    def _rate_scale(self, week_idx: np.ndarray | int) -> np.ndarray:
        """(sims, teams) multiplier for claims made after week index
        ``week_idx`` (per simulation), for the next week's games: index
        ``lag - 1`` is a claim on this week's waivers."""
        n = self.model.n
        if not self._live or not self.model.weeks:
            return np.ones((n, self.n_teams))
        weeks = self.model.weeks
        k = np.broadcast_to(np.asarray(week_idx), (n,))
        cal = np.array(weeks)[np.clip(k + 1, 0, len(weeks) - 1)]
        out = np.ones((n, self.n_teams))
        reg = int(self.model.reg_weeks)
        phase = np.where(cal > reg, "playoffs", np.where(cal > reg - 3, "late", "early"))
        for ph, mult in self._live.items():
            sel = phase == ph
            if sel.any():
                out[sel] = mult.T[sel]
        return out

    def claim_odds(self, x: PlayerRow) -> tuple[float, float]:
        """(chance another manager claims him this week, chance one ahead of
        you in the waiver order does). Each rival claims him with a chance
        that depends on whether he would start for them and whether he is in
        the news, scaled by how active that manager has been. A free agent
        not on waivers is no claim at all: he is yours the moment you add him."""
        if x.on_waivers is False:
            return 0.0, 0.0
        fit = pickup_fit(self.snapshot.profile)
        if fit is not None:
            # Measured in this league: the chance a rival picks him up within
            # a week, by how widely he is rostered across the platform. The
            # ones ahead of you get him first in proportion to their number.
            z = fit["intercept"] + fit["slope"] * float(x.percent_owned or 0.0) / 100.0
            anyone = 1.0 / (1.0 + math.exp(-z))
            # Measured over the season: each rival's share of it set so the
            # early-season total is the fit, then scaled by how live he is now.
            others = [i for i in range(self.n_teams) if i != self.mine]
            if not others or anyone <= 0.0:
                return 0.0, 0.0
            now = self._rate_scale(self.model.lag - 1).mean(axis=0)
            early = self._live["early"].mean(axis=1) if self._live else np.ones(self.n_teams)
            c = -math.log(1.0 - min(anyone, 0.999)) / float(sum(early[i] for i in others))
            none_all = math.exp(-c * float(sum(now[i] for i in others)))
            none_ahead = math.exp(-c * float(sum(now[i] for i in others if self.ranks[i] < self.rank)))
            return 1.0 - none_all, 1.0 - none_ahead
        weeks = max(int(self.snapshot.week) - 1, 1)
        news = any(s.startswith("next man up") for s in x.signals)
        slots = self.snapshot.starting_slots
        none_all = none_ahead = 1.0
        scale = self._rate_scale(self.model.lag - 1).mean(axis=0)
        for i, t in enumerate(self.snapshot.teams):
            if i == self.mine:
                continue
            active = 0.6 if t.acquisitions is None else float(np.clip(t.acquisitions / weeks, 0.3, 1.0))
            want = CLAIM_IF_STARTS if would_start(x, t.roster, slots) else CLAIM_IF_NEWS if news else CLAIM_OTHERWISE
            p = min(active * want * float(scale[i]), 1.0)
            none_all *= 1.0 - p
            if self.ranks[i] < self.rank:
                none_ahead *= 1.0 - p
        return 1.0 - none_all, 1.0 - none_ahead

    @staticmethod
    def _hold_units_now(snapshot: LeagueSnapshot, cfg: Config, p_playoffs: float) -> bool:
        """Holding a defence or kicker for the playoffs costs a bench spot
        until then, which the simulation prices too cheaply: so only in the
        last few regular-season weeks, or when the playoffs are near certain
        (config ``roster.playoff_units``)."""
        conf = (cfg.raw.get("roster") or {}).get("playoff_units") or {}
        reg = int((snapshot.rules or {}).get("regular_season_weeks") or 14)
        from_week = reg + 1 - int(conf.get("weeks_before_playoffs", 3))
        return int(snapshot.week) >= from_week or p_playoffs >= float(conf.get("sure_of_playoffs", 0.95))

    @staticmethod
    def _playoff_weeks(snapshot: LeagueSnapshot) -> list[int]:
        rules = snapshot.rules or {}
        reg = int(rules.get("regular_season_weeks") or 14)
        rounds = max(int(np.ceil(np.log2(max(int(rules.get("playoff_teams") or 4), 2)))), 1)
        end = reg + rounds * max(int(rules.get("playoff_round_weeks") or 1), 1)
        return list(range(max(reg + 1, int(snapshot.week)), end + 1))

    @staticmethod
    def _level(p: PlayerRow, week: int, now: int | None = None) -> float:
        """What a unit is worth in ``week``: the week's own projection when
        that is this week (``now``), the number the lineup and the streaming
        table use; season value times the schedule for the weeks after."""
        if week == now and p.projection is not None:
            return float(p.projection)
        sched = p.schedule or {}
        return float(p.ros_value or 0.0) * float(sched.get(week, sched.get(str(week), 1.0)))

    @staticmethod
    def _late(p: PlayerRow, weeks: list[int], weights: dict[int, float] | None = None,
              now: int | None = None) -> float:
        """What he is worth in each playoff week (:meth:`_level`), averaged
        over the weeks (by what a point in each is worth, when that is known)."""
        w = np.array([max((weights or {}).get(k, 0.0), 0.0) for k in weeks])
        w = w if w.sum() > 0 else np.ones(len(weeks))
        return float(np.average([TitleEngine._level(p, k, now) for k in weeks], weights=w))

    @staticmethod
    def _playoff_units(snapshot: LeagueSnapshot) -> list[PlayerRow]:
        """The free-agent defences and kickers with the best playoff weeks:
        the best few by their level over those weeks, plus the best for each
        single week (one that is only good in week 17 is a week-17 stream).
        ``_rank_units`` trims them once the weeks' values are known."""
        weeks, now = TitleEngine._playoff_weeks(snapshot), int(snapshot.week)
        if not weeks:
            return []
        out: list[PlayerRow] = []
        for pos, n in UNITS_EACH.items():
            pool = [p for p in snapshot.free_agents if p.position == pos and p.team and p.ros_value is not None
                    and p.schedule]
            picked = sorted(pool, key=lambda p: -TitleEngine._late(p, weeks, now=now))[:n]
            picked += [max(pool, key=lambda p, k=k: TitleEngine._level(p, k, now)) for k in weeks if pool]
            out.extend({p.player_id: p for p in picked}.values())
        return out

    @staticmethod
    def _rank_units(units: list[PlayerRow], weeks: list[int], weights: dict[int, float],
                    now: int | None = None) -> list[PlayerRow]:
        """The units to price: per position the best few by the weeks' values
        (a point in week 16 or 17 is worth about twice one in week 15, none if
        you have a bye), and the best for each of the two most valuable weeks."""
        out: list[PlayerRow] = []
        top = sorted(weeks, key=lambda k: -weights.get(k, 0.0))[:2]
        for pos, n in UNITS_EACH.items():
            pool = [p for p in units if p.position == pos]
            picked = sorted(pool, key=lambda p: -TitleEngine._late(p, weeks, weights, now))[:n]
            picked += [max(pool, key=lambda p, k=k: TitleEngine._level(p, k, now)) for k in top if pool]
            out.extend({p.player_id: p for p in picked}.values())
        return out

    def playoff_weeks_ahead(self, snapshot: LeagueSnapshot) -> bool:
        """True while the playoff weeks are still to be played."""
        weeks = self._playoff_weeks(snapshot)
        return bool(weeks) and int(snapshot.week) <= weeks[-1]

    def unit_table(self, snapshot: LeagueSnapshot, per: int = 5, positions: tuple[str, ...] | None = None) -> dict | None:
        """Defences and kickers (or ``positions``) by playoff week, yours
        beside the best on the wire, for the Streamers tab (quarterbacks: the
        Waivers tab); None when there is nothing to show."""
        weeks = [k for k in self._playoff_weeks(snapshot) if k >= int(snapshot.week)]
        # A week you do not play (a bye, or after you are out) is left off,
        # when the season model has said which weeks count.
        if any(self.week_weights.get(k, 0.0) > 0 for k in weeks):
            weeks = [k for k in weeks if self.week_weights.get(k, 0.0) > 0]
        if not weeks:
            return None
        me = snapshot.my_team
        now = int(snapshot.week)

        def level(p: PlayerRow, k: int) -> float:
            return self._level(p, k, now)

        def late(p: PlayerRow) -> float:
            w = np.array([max(self.week_weights.get(k, 0.0), 0.0) for k in weeks])
            w = w if w.sum() > 0 else np.ones(len(weeks))
            return float(np.average([level(p, k) for k in weeks], weights=w))

        rows = []
        for pos in positions or tuple(UNITS_EACH):
            mine = [p for p in me.roster if p.position == pos and p.schedule and p.ros_value is not None
                    and not p.in_ir_slot and not p.is_long_term_out]
            wire = [p for p in snapshot.free_agents if p.position == pos and p.team and p.schedule
                    and p.ros_value is not None and not p.is_long_term_out]
            # Bold: the best that week among yours and the wire.
            best = {k: max(mine + wire, key=lambda p, k=k: level(p, k)).player_id
                    for k in weeks if mine or wire}
            top_wire = {max(wire, key=lambda p, k=k: level(p, k)).player_id for k in weeks if wire}
            keep = sorted(wire, key=lambda p: -late(p))[:per]
            keep += [p for p in wire if p.player_id in top_wire and p not in keep]
            for p in mine + keep:
                rows.append({"pos": pos, "name": p.name, "team": p.team, "mine": p in mine,
                             "rostered": p.percent_owned,
                             "levels": [level(p, k) for k in weeks],
                             "score": late(p),
                             "best": [k for k in weeks if best.get(k) == p.player_id]})
        return {"weeks": weeks, "weights": {k: self.week_weights.get(k, 0.0) for k in weeks}, "rows": rows} if rows else None

    @staticmethod
    def _upside_candidates(snapshot: LeagueSnapshot, pool: list[PlayerRow]) -> dict[str, str]:
        """Upside a ranking by today's value never reaches: backs one injury
        from a lead role, rookies, players whose opportunity just rose. Their
        average is low, so they are added to the list on purpose; what the
        upside is worth is left to P(title) -- more when you are behind, when
        only the seasons where something breaks right end in a title."""
        out: dict[str, str] = {}
        ids = {p.player_id for p in pool}
        # The biggest waiver stories: a backup starting now because the man
        # ahead of him is out. His season value is low -- it assumes the lead
        # comes back -- so a ranking by it never reaches him; the season
        # simulation prices how long the job lasts and whether he keeps it.
        stepping = []
        for q in pool:
            why = next((sig for sig in q.signals if sig.startswith("next man up: ")), "")
            if why:
                stepping.append((q, why.removeprefix("next man up: ").split(" (")[0]))
        stepping.sort(key=lambda t: -float(t[0].projection or 0.0))
        per_pos: dict[str, int] = {}
        for q, why in stepping:                      # a few at each position: QBs project highest
            if per_pos.get(q.position, 0) < STEPPING_EACH:
                per_pos[q.position] = per_pos.get(q.position, 0) + 1
                out[q.player_id] = f"stepping in: {why}"
        if is_final(snapshot):
            return out                               # no weeks left for a role to grow into
        cuffs = sorted(((pid, lead, gain) for pid, (lead, gain) in handcuffs(snapshot).items() if pid in ids),
                       key=lambda t: -t[2])
        for pid, lead, _gain in [c for c in cuffs if c[0] not in out][:UPSIDE_EACH]:
            out[pid] = f"next in line behind {lead.name}"
        by_value = sorted(pool, key=lambda p: -float(p.ros_value or 0.0))

        def take(picks: list[PlayerRow], text: str) -> None:
            per: dict[str, int] = {}
            for q in picks:
                if q.player_id not in out and per.get(q.position, 0) < UPSIDE_BY_POS.get(q.position, 0):
                    per[q.position] = per.get(q.position, 0) + 1
                    out[q.player_id] = text

        take([q for q in by_value if q.experience == 0], "rookie: roles grow, and his outlook moves more")
        take([q for q in by_value if any(s.startswith("opportunity up") for s in q.signals)], "his role is growing")
        return out

    # -- building blocks -------------------------------------------------
    def worth(self) -> dict[str, np.ndarray]:
        """Per simulated season, what each player on your roster is worth to
        your title: won with him minus won without him, his spot filled from
        the wire. The roster tab shows it; drops are tried cheapest first."""
        if self._worth is None:
            ids = [p.player_id for p in self.me.roster]
            self._worth = {pid: self.base_won - self._won([i for i in ids if i != pid]) for pid in ids}
        return self._worth

    def worth_mean(self) -> dict[str, float]:
        return {pid: float(w.mean()) for pid, w in self.worth().items()}

    def _won(self, roster_ids: list[str], rivals: dict[str, np.ndarray] | None = None, **kw) -> np.ndarray:
        """Per simulated season: 1 if you win the title with this roster
        (and ``rivals`` -- other teams' scores after they land a player)."""
        # The same roster is priced more than once (a move, the free-agent
        # table, a waiver plan): the simulation is fixed, so the answer is too.
        key = tuple(sorted(roster_ids)) if not rivals and not kw else None
        cache = self.__dict__.setdefault("_won_cache", {})
        if key is not None and key in cache:
            return cache[key]
        scores = self._my_scores(roster_ids, **kw)
        if self.objective == "wins":
            won = self._left_wins({**(rivals or {}), self.me.team_id: scores})
        else:
            champ = self.model.champion(override={**(rivals or {}), self.me.team_id: scores})
            won = (champ == self.mine).astype(float)
        if key is not None:
            won.setflags(write=False)          # shared: a caller must not change it in place
            cache[key] = won
        return won

    def _outcome(self, override: dict[str, np.ndarray] | None) -> np.ndarray:
        """Per season, what is played for: the title, or (spoiler mode) the
        share of the remaining games won."""
        if self.objective == "wins":
            return self._left_wins(override)
        override = dict(override or {})
        override.setdefault(self.me.team_id, self._my_base)
        champ = self.model.champion(override=override)
        return (champ == self.mine).astype(float)

    def _my_scores(self, roster_ids: list[str], **kw) -> np.ndarray:
        """Your weekly scores with ``roster_ids``. In spoiler mode, after this
        week your defence and kicker are streamed (filled from the wire, the
        same for every roster): a defence's later matchups are picked again
        each week, but a player on bye this week still counts for the games
        after it."""
        # This week a slot your roster cannot fill stays empty: a free agent in
        # it would be a second move (DECISIONS.md, "A dropped starter's slot
        # this week").
        scores = self.model.team_scores(roster_ids, owner=self.me.team_id, no_wire_now=True, **kw)
        if self.objective != "wins":
            return scores
        later = [k for k, w in enumerate(self.model.weeks) if w > int(self.snapshot.week)]
        if not later:
            return scores
        pos = {p.player_id: p.position for p in self.model.players}
        keep = [i for i in roster_ids if pos.get(i) not in STREAMED]
        if len(keep) == len(roster_ids):
            return scores
        kw = {k: ({i: v for i, v in val.items() if i in keep} if k in ("available_from", "gone_from") and val else val)
              for k, val in kw.items()}
        scores = scores.copy()
        scores[:, later] = self.model.team_scores(keep, owner=self.me.team_id, **kw)[:, later]
        return scores

    def _left_wins(self, override: dict[str, np.ndarray] | None) -> np.ndarray:
        """Per simulated season: the share of your remaining regular-season
        games you win (a tie half), with ``override`` teams' scores (yours, if
        not given, as the roster stands: ``_my_scores``)."""
        override = dict(override or {})
        override.setdefault(self.me.team_id, self._my_base)
        wins, _points, _results = self.model._regular_season(self.model._scores(override))
        return (wins[self.mine] - self._wins_now) / max(self._games_left, 1)

    # -- rivals on the wire ---------------------------------------------
    def _claimant(self, add: PlayerRow, week_idx: np.ndarray | int | None = None) -> np.ndarray:
        """Per simulation: the rival (team index) whose claim would win him on
        a breakout if you do not claim, or -1 when no rival claims. Each rival
        claims at the league's activity rate; among claimants the best waiver
        priority wins. Drawn per player (seeded by who he is), so the same
        rival does not land every breakout in a season."""
        k = self.model.lag - 1 if week_idx is None else week_idx
        key = (add.player_id, np.asarray(k).tobytes())
        if key in self._claimant_cache:
            return self._claimant_cache[key]
        # Keyed on who he is, not where he sits in the player list. The claim
        # rate is each rival's in the week he would claim: lower for a team
        # out of the playoffs in that season, near nil in the playoff weeks.
        rng = np.random.default_rng([self._seed, 7, zlib.crc32(str(add.player_id).encode())])
        rate = league_activity(self.snapshot, add.position) * self._rate_scale(k)
        claims = rng.random((self.model.n, self.n_teams)) < np.minimum(rate, 1.0)
        claims[:, self.mine] = False
        masked = np.where(claims, self.ranks[None, :], np.inf)
        who = np.where(claims.any(axis=1), masked.argmin(axis=1), -1)
        self._claimant_cache[key] = who
        return who

    def _rival_scores(self, add: PlayerRow, joins_at: np.ndarray, gets: np.ndarray,
                      claimant: np.ndarray) -> dict[str, np.ndarray]:
        """Weekly scores of every rival who lands him (in the seasons ``gets``),
        from the week after his breakout, in place of his weakest player."""
        out = {}
        for t_idx in np.unique(claimant[gets & (claimant >= 0)]):
            team = self.snapshot.teams[int(t_idx)]
            joins = np.where(gets & (claimant == t_idx), joins_at, 10_000)
            ids = [p.player_id for p in team.roster] + [add.player_id]
            # He makes room with a bench body -- or, with no bench, his weakest
            # player at the new man's position -- never by cutting the only
            # player who fills a slot (his only tight end left his TE slot
            # empty, and a rival landing a player read as a gain for you).
            from .waivers import lineup_slots

            skill = [p for p in team.roster if not p.in_ir_slot and p.position in SKILL]
            # In the last week only this week's points are worth keeping.
            last = self.model.lag + 1 >= len(self.model.weeks)
            value = lambda p: float((p.week_value if last else p.ros_value) or 0.0)  # noqa: E731
            starts = lineup_slots([p for p in team.roster if not p.in_ir_slot], self.snapshot.starting_slots, value)
            bench = [p for p in skill if p.player_id not in starts] or [p for p in skill if p.position == add.position]
            worst = sorted(bench, key=value)
            gone = {worst[0].player_id: joins} if worst else {}
            # Only the seasons he lands there are scored again: in the rest
            # the rival's roster is the one he has, scored once and kept.
            hit = np.flatnonzero(joins < 10_000)
            scores = self._rival_as_is(team).copy()
            if hit.size:
                scores[hit] = self.model.team_scores(ids, available_from={add.player_id: joins},
                                                     gone_from=gone, owner=team.team_id, _sims=hit)
            out[team.team_id] = scores
        return out

    def _rival_as_is(self, team) -> np.ndarray:
        """A team's weekly scores with the roster it has (read-only, shared)."""
        cache = self.__dict__.setdefault("_as_is_cache", {})
        if team.team_id not in cache:
            scores = self.model.team_scores([p.player_id for p in team.roster], owner=team.team_id)
            scores.setflags(write=False)
            cache[team.team_id] = scores
        return cache[team.team_id]

    def stand_pat(self, add: PlayerRow, drop: PlayerRow) -> np.ndarray:
        """Per season: you win the title if you pass on him, and a rival
        claims him when he breaks out."""
        key = (add.player_id, drop.player_id)
        if key not in self._stand_pat_cache:
            k = self._breakout_week(add, drop)
            breaks = k <= len(self.model.weeks)
            claimant = self._claimant(add, k)
            rivals = self._rival_scores(add, k + 1, breaks, claimant)
            self._stand_pat_cache[key] = self._outcome(rivals or None)
        return self._stand_pat_cache[key]

    def _breakout_week(self, add: PlayerRow, drop: PlayerRow) -> np.ndarray:
        """First week index (>= 1) each simulation shows him breaking out, or
        a week past the season when he never does."""
        if add.player_id in self.stash:
            return self._return_week(add)
        lv = self.model.futures.levels
        xa, xd = self.model.pid[add.player_id], self.model.pid.get(drop.player_id)
        lx = lv[:, xa, :]
        ld = lv[:, xd, :] if xd is not None else np.zeros_like(lx)
        start = float(add.ros_value or 0.0)
        hit = (lx >= ld + BREAKOUT_MARGIN) & (lx >= start + BREAKOUT_MARGIN)
        hit[:, : self.model.lag + 1] = False         # this week is already being claimed on
        k = np.where(hit.any(axis=1), hit.argmax(axis=1), lv.shape[2] + 1)
        return k

    def _return_week(self, add: PlayerRow) -> np.ndarray:
        """First week index each simulation has him back on the field (after
        this week), or a week past the season when he never is."""
        played = self.model.futures.played
        lv = self.model.futures.levels
        x = self.model.pid[add.player_id]
        on = (played[:, x, :] if played is not None else lv[:, x, :] > 0).copy()
        on[:, : self.model.lag + 1] = False
        return np.where(on.any(axis=1), on.argmax(axis=1), lv.shape[2] + 1)

    def _options(self, x: PlayerRow, worth: dict[str, float]) -> list[tuple[PlayerRow, np.ndarray, str]]:
        """Every way onto your roster worth pricing for ``x``, priced per
        season: (the player who goes, title wins, how). A bench spot for one
        of the usual drops; for a player the IR slot takes, an open slot (your
        least valuable player goes when he returns) or a filled one (its
        occupant goes now)."""
        out = [(y, self.value_now(x, y, per_sim=True), "")
               for y in drop_candidates(self.me.roster, x, self.n_drops, worth, drop_limits(self.snapshot))]
        if not self.ir_slots or x.status not in IR_ELIGIBLE_STATUSES:
            return out
        later = self.later_drop(x, worth)
        if self.ir_open and later is not None:
            out.append((later, self.value_stash(x, None, later, per_sim=True), "ir-open"))
        for occ in (p for p in self.me.roster if p.in_ir_slot):
            out.append((occ, self.value_stash(x, occ, later, per_sim=True), "ir-swap"))
        return out

    def later_drop(self, x: PlayerRow, worth: dict[str, float]) -> PlayerRow | None:
        """Who goes when a stash comes back and needs a bench spot: the
        cheapest drop for him."""
        pool = _droppable(self.me.roster, x, worth, drop_limits(self.snapshot))
        return pool[0] if pool else None

    def value_stash(self, add: PlayerRow, drop: PlayerRow | None, later: PlayerRow | None,
                    per_sim: bool = False):
        """P(title) stashing him in an IR slot: ``drop`` (an IR occupant) goes
        now, ``later`` the week he is back on the field."""
        roster = [p.player_id for p in self.me.roster if drop is None or p.player_id != drop.player_id]
        gone = {later.player_id: self._return_week(add)} if later is not None else {}
        won = self._won(roster + [add.player_id], gone_from=gone)
        return won if per_sim else float(won.mean())

    def _won_move(self, m: TitleMove) -> np.ndarray:
        """Per season: title wins making move ``m`` the way it says."""
        if m.how:
            return self.value_stash(m.add, m.drop if m.how == "ir-swap" else None,
                                    m.later if m.how == "ir-swap" else m.drop, per_sim=True)
        return self.value_now(m.add, m.drop, per_sim=True)

    def value_wait(self, add: PlayerRow, drop: PlayerRow, rank: int, per_sim: bool = False):
        """P(title) if you hold, and claim him the week after he breaks out.
        You get him when no rival who also claims holds a better priority;
        otherwise that rival does."""
        roster = [p.player_id for p in self.me.roster]
        k = self._breakout_week(add, drop)
        breaks = k <= len(self.model.weeks)
        claimant = self._claimant(add, k)
        rival_rank = np.where(claimant >= 0, self.ranks[np.maximum(claimant, 0)], np.inf)
        got = breaks & (rank < rival_rank)
        joins = np.where(got, k + 1, 10_000)
        rivals = self._rival_scores(add, k + 1, breaks & ~got, claimant)
        # Your own scores change only in the seasons you land him.
        hit = np.flatnonzero(got)
        scores = self._my_base.copy()
        if hit.size:
            scores[hit] = self._my_scores(roster + [add.player_id], available_from={add.player_id: joins},
                                          gone_from={drop.player_id: joins}, _sims=hit)
        won = self._outcome({**rivals, self.me.team_id: scores})
        return won if per_sim else float(won.mean())

    def value_now(self, add: PlayerRow, drop: PlayerRow, per_sim: bool = False):
        # The same pair is priced by the waiver moves and the add/drop table.
        cache = self.__dict__.setdefault("_now_cache", {})
        key = (add.player_id, drop.player_id)
        won = cache.get(key)
        if won is None:
            roster = [p.player_id for p in self.me.roster if p.player_id != drop.player_id] + [add.player_id]
            rivals = self._dropped_to_rival(drop, [add])
            won = self._won(roster, rivals=rivals) if rivals else self._won(roster)
            won.setflags(write=False)          # shared: a caller must not change it in place
            cache[key] = won
        return won if per_sim else float(won.mean())

    def won_with(self, roster: list[PlayerRow]) -> np.ndarray:
        """Per season: title wins with this roster instead of yours, every
        player it drops back on the wire (:meth:`_dropped_to_rival`). A rival
        who lands two of them gains what each adds alone."""
        now, then = {p.player_id for p in self.me.roster}, {p.player_id for p in roster}
        adds = [p for p in roster if p.player_id not in now]
        rivals: dict[str, np.ndarray] = {}
        for d in self.me.roster:
            if d.player_id in then:
                continue
            for tid, scores in self._dropped_to_rival(d, adds).items():
                as_is = self._rival_as_is(self.snapshot.team(tid))
                rivals[tid] = rivals.get(tid, as_is) + (scores - as_is)
        ids = [p.player_id for p in roster]
        return self._won(ids, rivals=rivals) if rivals else self._won(ids)

    def opponent_claims(self, drop: PlayerRow) -> float:
        """Share of seasons this week's opponent is the one who takes him."""
        m = self.snapshot.matchup
        if m is None or m.opponent_team_id not in self.model.team_index:
            return 0.0
        return float((self._drop_claimant(drop) == self.model.team_index[m.opponent_team_id]).mean())

    def _dropped_to_rival(self, drop: PlayerRow, adds: list[PlayerRow]) -> dict[str, np.ndarray]:
        """A player you drop goes back on the wire. One worth more than the
        free agents already there (above his position's replacement level)
        is claimed by a rival, in the seasons one claims him: for this week's
        game when he clears waivers before it (``adds`` say when he leaves
        your roster; :func:`dropped.in_time`), else for the next. In time, a
        better projection this week than the wire's is enough --
        the same claim draw as a breakout; anyone below it changes nothing
        (the wire already holds better)."""
        cache = self.__dict__.setdefault("_dropped_cache", {})
        now = in_time(self.snapshot, self.cfg, drop, adds)
        beats = now and float(drop.projection or 0.0) > best_free(self.snapshot, drop.position,
                                                                  {a.player_id for a in adds})
        key = (drop.player_id, now, beats)
        if key in cache:
            return cache[key]
        out: dict[str, np.ndarray] = {}
        if self._repl is None:
            self._repl = replacement_levels(self.snapshot)
        level = self._repl.get(drop.position)
        if (drop.position in DROP_TO_RIVAL and drop.player_id in self.model.pid
                and (beats or (level is not None and float(drop.ros_value or 0.0) > level))):
            claimant = self._drop_claimant(drop)
            joins = np.full(self.model.n, self.model.lag + (0 if now else 1))
            out = self._rival_scores(drop, joins, claimant >= 0, claimant)
        cache[key] = out
        return out

    def _drop_claimant(self, drop: PlayerRow) -> np.ndarray:
        """Per simulation: the rival who takes a player you drop (-1: nobody).
        The chance anyone does is the measured curve in how widely he is
        rostered (:func:`drop_claim_fit`), shared among the rivals by how live
        each is this week; the best waiver priority among them gets him. With
        no fit for his position, the breakout claim draw (:meth:`_claimant`)."""
        cache = self.__dict__.setdefault("_drop_claimant_cache", {})
        if drop.player_id in cache:
            return cache[drop.player_id]
        ab = drop_claim_fit(self.cfg, drop.position)
        multi = drop_claim_multi(self.cfg, drop.position)
        if ab is None and multi is None:
            who = self._claimant(drop)
        else:
            owned = float(drop.percent_owned or 0.0) / 100.0
            if multi is not None:
                starter = producing_like_a_starter(self.snapshot, drop)
                healthy = drop.status not in OUT_STATUSES and not drop.is_long_term_out
                x = [1.0, owned, float(starter), float(healthy), float(starter and healthy)]
                anyone = 1.0 / (1.0 + math.exp(-sum(b * v for b, v in zip(multi, x))))
            else:
                anyone = 1.0 / (1.0 + math.exp(-(ab[0] + ab[1] * owned)))
            scale = self._rate_scale(self.model.lag - 1)                       # (sims, teams)
            early = (self._live["early"].T if self._live else np.ones_like(scale))
            others = [i for i in range(self.n_teams) if i != self.mine]
            # Hazards set so the early-season league total is the fitted chance, then scaled by liveness.
            c = -math.log(1.0 - min(anyone, 0.999)) / max(float(early[:, others].sum(axis=1).mean()), 1e-9)
            p = 1.0 - np.exp(-c * scale)
            # A healthy player who would clearly start for a rival: that rival
            # claims him as he would a pickup who starts for him (the archive
            # cannot show this -- a healthy star is all but never dropped, and
            # a star dropped after getting hurt looks healthy there). It also
            # sends him to the teams that need him.
            if drop.status not in OUT_STATUSES and not drop.is_long_term_out:
                weeks = max(int(self.snapshot.week) - 1, 1)
                slots = self.snapshot.starting_slots
                for i, t in enumerate(self.snapshot.teams):
                    if i == self.mine or not would_start(drop, t.roster, slots):
                        continue
                    active = 0.6 if t.acquisitions is None else float(np.clip(t.acquisitions / weeks, 0.3, 1.0))
                    need = np.minimum(CLAIM_IF_STARTS * active * scale[:, i], 1.0)
                    p[:, i] = 1.0 - (1.0 - p[:, i]) * (1.0 - need)
            rng = np.random.default_rng([self._seed, 11, zlib.crc32(str(drop.player_id).encode())])
            claims = rng.random((self.model.n, self.n_teams)) < p
            claims[:, self.mine] = False
            masked = np.where(claims, self.ranks[None, :], np.inf)
            who = np.where(claims.any(axis=1), masked.argmin(axis=1), -1)
        cache[drop.player_id] = who
        return who

    def drop_cost(self, add: PlayerRow, drop: PlayerRow) -> tuple[float, float, str]:
        """What a drop going to a rival costs this move: (title odds lost,
        share of seasons a rival takes him, who most often). Zero when he is
        no better than the wire."""
        if not self._dropped_to_rival(drop, [add]):
            return 0.0, 0.0, ""
        roster = [p.player_id for p in self.me.roster if p.player_id != drop.player_id] + [add.player_id]
        cost = float(self._won(roster).mean()) - self.value_now(add, drop)
        who = self._drop_claimant(drop)
        share = float((who >= 0).mean())
        name = ""
        if share > 0:
            name = self.snapshot.teams[int(np.bincount(who[who >= 0], minlength=self.n_teams).argmax())].name
        return cost, share, name

    def priority_cost(self, exclude: str) -> float:
        """Title odds lost on the best future contested claim if you drop to
        the back of the order now (the claim in question excluded)."""
        gaps = self._priority_gaps()
        return max((g for pid, g in gaps.items() if pid != exclude), default=0.0)

    def _priority_gaps(self) -> dict[str, float]:
        """For the top free agents: what your current rank is worth over last
        place on a wait-and-claim for him. Computed once and shared."""
        if getattr(self, "_gaps", None) is not None:
            return self._gaps
        self._gaps = {}
        if not self.priority_waivers or self.rank >= self.n_teams:
            return self._gaps
        worth = self.worth_mean()
        worst = sorted([p for p in self.me.roster if not p.in_ir_slot and p.position in SKILL],
                       key=lambda p: (worth.get(p.player_id, 0.0), float(p.ros_value or 0.0)))
        if not worst:
            return self._gaps
        drop = worst[0]
        for z in self.candidates[:6]:
            self._gaps[z.player_id] = max(
                self.value_wait(z, drop, self.rank) - self.value_wait(z, drop, self.n_teams), 0.0)
        return self._gaps

    def confirmation(self) -> TitleEngine:
        """The same league on a second, independent simulation (another
        seed): what the shortlisted moves -- and trades -- are judged on."""
        if self._check is None:
            args = {**self._args, "n_sims": max(int(self._args["n_sims"]), int(self._confirm_sims or 0))}
            self._check = TitleEngine(self.snapshot, self.cfg, seed=self._seed + CONFIRM_SEED,
                                      confirm=False, **args)
            self._check.market = self.market
        return self._check

    def _settle(self, best: TitleMove, now: np.ndarray) -> bool:
        """Price everything about a move but its way in (``best.p_now`` and
        ``now``, its title wins per season): standing pat, waiting, the
        noise, the verdict and the reasons. False when it is not worth a
        move against standing pat."""
        x = best.add
        pat = self.stand_pat(x, best.drop)
        best.p_free, best.p_base = self.base, float(pat.mean())
        k = self._breakout_week(x, best.drop)
        claimant = self._claimant(x, k)
        breaks = k <= len(self.model.weeks)
        lands = breaks & (claimant >= 0)
        best.rival_share = float(lands.mean())
        if lands.any():
            top = np.bincount(claimant[lands], minlength=self.n_teams).argmax()
            best.rival_name = self.snapshot.teams[int(top)].name
        wait = self.value_wait(x, best.drop, self.rank, per_sim=True)
        ref = wait if wait.mean() >= pat.mean() else pat
        best.p_wait = float(wait.mean())
        best.noise = float((now - ref).std() / np.sqrt(len(now)))
        # Adding a free agent spends no waiver priority.
        best.priority_cost = 0.0 if x.on_waivers is False else self.priority_cost(x.player_id)
        if best.net >= claim_bar(x, best.noise):
            best.verdict = "claim"
        elif best.net > 0:
            best.verdict = "lean"
        else:
            best.verdict = "wait"
        best.reasons = self._reasons(best)
        return best.gain_now >= MIN_GAIN

    def _confirmed(self, moves: list[TitleMove]) -> list[TitleMove]:
        """``moves`` (chosen on this simulation) priced again on
        :meth:`confirmation`: the numbers and the verdict come from the fresh
        seasons; the choice comes from this one -- a move the second run reads
        as no gain is still shown, as "wait", not swapped for one the second
        run happens to like. The caller orders the result by the fresh verdict."""
        check = self.confirmation()
        out = []
        for m in moves:
            if m.add.player_id not in check.model.pid:
                continue
            c = TitleMove(add=m.add, drop=m.drop, p_now=0.0, p_wait=0.0, p_base=check.base,
                          priority_cost=0.0, verdict="skip", how=m.how, later=m.later)
            if m.drop_options:
                # The drops the first pass could not separate, on the new seasons.
                options = toss_ups([(q, check.value_now(m.add, q, per_sim=True)) for q, _p in m.drop_options],
                                   check.market_value, floor=check.base, worth=check._keep_for())
                c.drop = options[0][0]
                c.drop_options = options if len(options) > 1 else []
            now = check._won_move(c)
            c.p_now = float(now.mean())
            check._settle(c, now)
            c.reasons.insert(1, f"checked on a second, independent simulation (the first, which picked "
                                f"him out of {len(self.candidates)}, read {m.gain_now * 100:+.1f})")
            out.append(c)
        return out

    # -- the recommendation ----------------------------------------------
    # -- blocks -----------------------------------------------------------
    @staticmethod
    def _block_candidates(snapshot: LeagueSnapshot) -> dict[str, list[tuple[PlayerRow, float]]]:
        """Rival team id -> the free agents who would most raise his lineup's
        projection this week (and by how much), best first. Only players whose
        game has not kicked off; at most :data:`BLOCKS_EACH` a rival."""
        from .waivers import best_lineup

        slots = snapshot.starting_slots
        key = lambda p: float(p.projection or 0.0)  # noqa: E731
        fas = [p for p in snapshot.free_agents if p.team and not p.locked and p.actual_points is None
               and (p.projection or 0.0) > 0.0 and not p.is_long_term_out]
        pool: list[PlayerRow] = []
        for pos in {p.position for p in fas}:
            pool += sorted((p for p in fas if p.position == pos), key=lambda p: -key(p))[:6]
        me = snapshot.my_team.team_id
        out = {}
        for t in snapshot.teams:
            if t.team_id == me:
                continue
            active = [p for p in t.roster if not p.in_ir_slot]
            _s, base = best_lineup(active, slots, key)
            gains = []
            for x in pool:
                _s2, with_x = best_lineup(active + [x], slots, key)
                if with_x - base >= BLOCK_MIN_GAIN:
                    gains.append((x, with_x - base))
            gains.sort(key=lambda g: -g[1])
            if gains:
                out[t.team_id] = gains[:BLOCKS_EACH + 1]        # one more: his next-best pickup
        return out

    def _rivals_this_week(self) -> list[tuple[int, int, str]]:
        """(rival, his opponent, why) for each team whose game this week moves
        your odds: your opponent, and in the regular season each team whose
        loss is worth at least :data:`BLOCK_MIN_SWING` of your title odds."""
        k = self.model.lag
        week = int(self.model.weeks[k])
        out = []
        m = self.snapshot.matchup
        if m is not None and m.opponent_team_id in self.model.team_index:
            out.append((self.model.team_index[m.opponent_team_id], self.mine, "your opponent"))
        if self.objective != "title":
            return out
        scores = self.model._scores(None)
        wins, pts, results = self.model._regular_season(scores)
        for (w, ia, ib), res in results.items():
            if w != week or self.mine in (ia, ib):
                continue
            title = {}
            for a_wins in (1.0, 0.0):
                x = wins.copy()
                x[ia] += a_wins - res
                x[ib] -= a_wins - res
                title[a_wins] = float(np.mean(self.model._playoffs(scores, x, pts)[2] == self.mine))
            for r, o, lose, win in ((ia, ib, title[0.0], title[1.0]), (ib, ia, title[1.0], title[0.0])):
                if lose - win >= BLOCK_MIN_SWING:
                    out.append((r, o, f"your title odds are {lose:.1%} if he loses this week, {win:.1%} if he wins"))
        return out

    def blocks(self, top: int = 3) -> list[Block]:
        """Free agents worth holding this week so that a rival whose game
        matters to you cannot start them. Each rival is scored with the
        player for this week only, on the same seasons; what that costs you
        is counted over the pickup he would make instead (his next-best), and
        weighed by the chance he adds anyone at all. A waiver claim ahead of
        yours in the order blocks nothing. Only blocks whose net clears twice
        the simulation's noise are returned."""
        k = self.model.lag
        if k + 1 > len(self.model.weeks):
            return []
        worth = self.worth_mean()
        scale = self._rate_scale(k - 1).mean(axis=0)
        weeks = max(int(self.snapshot.week) - 1, 1)
        found: dict[str, tuple[PlayerRow, list[BlockedRival], np.ndarray]] = {}
        #: Every rival and pickup screened, worth it or not: what the page
        #: shows when no block clears the noise.
        self.block_screen: list[dict] = []
        for r, o, why in self._rivals_this_week():
            team = self.snapshot.teams[r]
            by = [(x, g) for x, g in self._block_pool.get(team.team_id, []) if x.player_id in self.model.pid]
            if not by:
                self.block_screen.append({"team": team.name, "why": why, "player": None})
                continue
            ids = [p.player_id for p in team.roster]
            # Against his scores as he stands, scored the same way (his own
            # place in the order, his settled week), so only the player differs.
            as_is = self._rival_as_is(team)
            base = self._outcome({team.team_id: as_is})
            effects = {}
            for x, _g in by:
                with_x = self.model.team_scores(ids + [x.player_id], available_from={x.player_id: k},
                                                gone_from={x.player_id: k + 1}, owner=team.team_id)
                effects[x.player_id] = (base - self._outcome({team.team_id: with_x}), with_x)
            sc0 = self.model._scores({team.team_id: as_is})
            p_win0 = float(np.mean(sc0[r, :, k] > sc0[o, :, k]))
            active = 0.6 if team.acquisitions is None else float(np.clip(team.acquisitions / weeks, 0.3, 1.0))
            p_adds = float(min(active * CLAIM_IF_STARTS * scale[r], 1.0))
            for x, _g in by[:BLOCKS_EACH]:
                eff, with_x = effects[x.player_id]
                rest = [e for pid, (e, _w) in effects.items() if pid != x.player_id]
                nxt = max(rest, key=lambda e: float(e.mean())) if rest else np.zeros_like(eff)
                marginal = eff - nxt if float(nxt.mean()) > 0 else eff
                ahead = x.on_waivers is not False and self.ranks[r] < self.rank
                p = 0.0 if ahead else p_adds
                n = math.sqrt(len(eff))
                self.block_screen.append({"team": team.name, "why": why, "player": x, "cost": float(eff.mean()),
                                          "cost_se": float(eff.std() / n), "marginal": float(marginal.mean()),
                                          "marginal_se": float(marginal.std() / n), "p_adds": p_adds,
                                          "ahead": ahead})
                if p <= 0.0 or float(marginal.mean()) <= 0.0:
                    continue
                sc1 = self.model._scores({team.team_id: with_x})
                riv = BlockedRival(team=team.name, why=why, p_adds=p, marginal=float(marginal.mean()),
                                   win_with=float(np.mean(sc1[r, :, k] > sc1[o, :, k])), win_without=p_win0)
                prev = found.get(x.player_id)
                found[x.player_id] = (x, (prev[1] if prev else []) + [riv],
                                      (prev[2] if prev else 0.0) + p * marginal)
        out = []
        for x, rivals, value in found.values():
            ways = [(y, self.value_now(x, y, per_sim=True))
                    for y in drop_candidates(self.me.roster, x, self.n_drops, worth, drop_limits(self.snapshot))]
            if not ways:
                continue
            y, won = max(ways, key=lambda t: float(t[1].mean()))
            own = won - self.base_won
            total = value + own
            noise = float(total.std() / math.sqrt(len(total)))
            v_noise = float(value.std() / math.sqrt(len(value)))
            b = Block(add=x, drop=y, rivals=rivals, value=float(value.mean()), own=float(own.mean()), noise=noise,
                      value_noise=v_noise)
            if b.net > 2.0 * noise and b.value > 2.0 * v_noise:
                out.append(b)
        out.sort(key=lambda b: -b.net)
        return out[:top]

    def moves(self, n: int = 5) -> list[TitleMove]:
        out: list[TitleMove] = []
        #: Upside plays priced and found not worth a move: (player, gain, why
        #: he was priced) -- so a name on every waiver list is seen to have
        #: been considered, with what he is worth to this roster.
        self.passed: list[tuple[PlayerRow, float, str]] = []
        if not self.model.weeks:
            return []
        worth = self.worth_mean()
        for x in self.candidates:
            best: TitleMove | None = None
            ways = self._options(x, worth)
            # The best way in decides; bench drops the simulation cannot tell
            # apart are all offered.
            priced = [(y, w) for y, w, how in ways if not how]
            won_by = {y.player_id: w for y, w, how in ways if not how}
            if ways:
                y, w, how = max(ways, key=lambda t: float(t[1].mean()))
                if how:
                    later = self.later_drop(x, worth) if how == "ir-swap" else None
                    best = TitleMove(add=x, drop=y, p_now=float(w.mean()), p_wait=0.0, p_base=self.base,
                                     priority_cost=0.0, verdict="skip", how=how, later=later)
                    won_by = {y.player_id: w}
                else:
                    options = toss_ups(priced, self.market_value, floor=self.base, worth=self._keep_for())
                    y, p_now = options[0]
                    best = TitleMove(add=x, drop=y, p_now=p_now, p_wait=0.0, p_base=self.base,
                                     priority_cost=0.0, verdict="skip",
                                     drop_options=options if len(options) > 1 else [])
            if best is None or best.p_now - self.base < MIN_GAIN - BLOCK_ALLOWANCE:
                if best is not None and x.player_id in self.upside:
                    self.passed.append((x, best.p_now - self.base, self.upside[x.player_id]))
                continue                  # too far short for blocking to rescue
            # Standing pat is not "he stays on the wire": if he breaks out, a
            # rival claims him. What that costs you is part of adding him now.
            if not self._settle(best, won_by[best.drop.player_id]):
                if x.player_id in self.upside:
                    self.passed.append((x, best.gain_now, self.upside[x.player_id]))
                continue
            out.append(best)
        rank = {"claim": 0, "lean": 1, "wait": 2}

        def order(ms: list[TitleMove]) -> None:
            ms.sort(key=lambda m: (rank[m.verdict], -m.net if m.verdict != "wait" else -m.gain_now))

        order(out)
        if self.confirm and out:
            self.passed += [(m.add, m.gain_now, self.upside[m.add.player_id]) for m in out[n:]
                            if m.add.player_id in self.upside]
            out = self._confirmed(out[:n])
            # The choice stays this run's (re-choosing on the second would
            # pick whichever player it read high by luck); the order is the
            # fresh seasons' verdict and edge, so the list reads as the numbers do.
            order(out)
            return self._finish(out, n)
        return self._finish(out, n)

    def _finish(self, out: list[TitleMove], n: int) -> list[TitleMove]:
        # Upside plays that cleared the bar but not the top n are passed too.
        self.passed += [(m.add, m.gain_now, self.upside[m.add.player_id]) for m in out[n:]
                        if m.add.player_id in self.upside]
        self.passed.sort(key=lambda t: -t[1])
        on = self.confirmation() if self.confirm else self
        for m in out[:n]:
            m.po_base = on.base_playoffs
            m.po_now = on.playoffs_with(m.add, m.drop, m)
        return out[:n]

    def playoffs_with(self, add: PlayerRow, drop: PlayerRow, move: TitleMove | None = None) -> float:
        """P(make the playoffs) adding him now and dropping ``drop`` (or, for
        a stash, the way ``move`` puts him on the roster)."""
        gone: dict = {}
        if move is not None and move.how:
            out_now = drop.player_id if move.how == "ir-swap" else None
            later = move.later if move.how == "ir-swap" else drop
            roster = [p.player_id for p in self.me.roster if p.player_id != out_now] + [add.player_id]
            if later is not None:
                gone = {later.player_id: self._return_week(add)}
        else:
            roster = [p.player_id for p in self.me.roster if p.player_id != drop.player_id] + [add.player_id]
        scores = self.model.team_scores(roster, owner=self.me.team_id, gone_from=gone)
        return float(self.model.odds(override={self.me.team_id: scores}).p_playoffs[self.mine])

    def _reasons(self, m: TitleMove) -> list[str]:
        pts = lambda v: f"{v * 100:+.1f}"      # noqa: E731
        bits = [f"{pts(m.gain_now)} points of title odds adding him now"]
        if not self.final:
            bits.append(f"{pts(m.p_wait - m.p_base)} if you wait and claim him when he breaks out")
        if m.priority_cost > 0:
            bits.append(f"your #{self.rank} priority is worth {m.priority_cost * 100:.1f} on future claims")
        if m.verdict == "lean":
            bits.append(f"edge {m.net * 100:+.2f} is inside the simulation's noise (+-{2 * m.noise * 100:.2f}): "
                        "it cannot tell this from standing pat, so claim only if you like him anyway")
        if not m.how:
            cost, share, who = self.drop_cost(m.add, m.drop)
            if share >= 0.05 and abs(cost) >= 0.0005:
                vs = self.opponent_claims(m.drop) if in_time(self.snapshot, self.cfg, m.drop, [m.add]) else 0.0
                if vs >= 0.005:
                    bits.append(f"{self.snapshot.opponent.name}, your opponent, takes {m.drop.name} in {vs:.0%} of "
                                "seasons, in time to play him against you this week")
                bits.append(f"{m.drop.name} back on the wire: a rival takes him in {share:.0%} of seasons (most "
                            f"often {who}), which costs you {cost * 100:.1f} -- counted in the number above")
        if m.add.on_waivers is False:
            bits.append("a free agent, not on waivers: add him now and he is yours (no claim, no priority spent)")
        else:
            anyone, _ahead = self.claim_odds(m.add)
            bits.append(f"about a {anyone:.0%} chance another manager claims him this week"
                        + (" -- he should still be there after waivers clear" if anyone < 0.2 else ""))
        if m.drop_options:
            bits.append(toss_up_text(m.drop_options, self.market_value, self.final))
        if not self.final and m.add.player_id in {u.player_id for u in self.playoff_units}:
            from .schedule import describe

            note = describe(m.add.schedule or {})
            bits.append("held for the playoff weeks" + (f": {note}" if note else "")
                        + " -- priced against streaming the slot from the wire every week")
        if m.how:
            bits.append(f"IR stash: {m.add.name} is {m.add.status.replace('_', ' ').lower()}; the simulation "
                        "draws whether and when he comes back (players on a reserve list, 2022-2025), and he "
                        "costs no roster spot until he does")
        if m.block_value >= BLOCK_NOTE and m.rival_name:
            bits.append(f"if you pass, a rival lands him in {m.rival_share:.0%} of seasons (most often "
                        f"{m.rival_name}), which costs you {m.block_value * 100:.1f} of that")
        if m.add.player_id in self.upside:
            bits.append(f"upside play: {self.upside[m.add.player_id]}")
        if m.add.ecr_ros_pos_rank and not self.final:
            from .consensus import note, our_ranks

            if getattr(self, "_our_ranks", None) is None:
                self._our_ranks = our_ranks(self.snapshot)
            second = note(m.add, self._our_ranks, self.cfg)
            if second:
                bits.append(second)
        bits.extend(m.add.signals)
        if m.add.usage:
            bits.append(m.add.usage)
        return bits
