"""How a player's outlook can move: simulated futures, week by week.

Rest-of-season decisions are not about today's projection; they are about
where a player's projection could go -- a role that grows, an injury, a
starter ahead of him going down -- and what that is worth to your team.
Each simulated future of a player is built from what was measured on
2021-2025 (see DECISIONS.md, "How a player's outlook can move"):

* **His true level** starts at today's per-game projection plus a
  persistent error (the projection is wrong by the same amount every week),
  ``PERSISTENT_ERROR * sqrt(level)``, then drifts as a random walk -- no
  momentum, spread growing with the square root of time, ~0.8-1.15 points a
  game per week by position, 23% wider for a rookie (4% for a second-year
  player), as their projections were measured to move.
* **Absences** fire at his position-and-level rate (a backup QB 46% a week,
  a 16+ back 6%), scaled for role loss, and last a measured number of games
  (half are one game; a quarter four or more).
* **Some absences end his season** -- a lost job, a release, a long
  injury. Who that happens to is read from his season so far: a player
  who has played few of his team's games, missed much of last season,
  sits deep on the depth chart or plays tight end loses the rest of his
  season far more often than his level says (``season_loss``; DECISIONS.md,
  "Who loses his season").
* **A backup quarterback takes the job or sits**: each simulated season
  gives a quarterback a lasting tilt toward playing or not (``role_spread``,
  tied to how wrong his projection is by ``role_corr``), so his games come
  in a run rather than scattered (DECISIONS.md, "The top of the season
  range").
* **The next man up** inherits part of a lead's opportunity while he is out:
  on average RB 0.55, QB 0.60, TE 0.35 of the gap, but drawn afresh for each
  absence with a wide spread (sd 0.8 at RB) -- some backups become the bell
  cow, some watch a third man get the work. When the lead comes back the
  backup keeps a quarter of what he took over, and the lead loses it: a
  takeover can stick (2021-2025 absences; see DECISIONS.md, "The next man
  up, speculated on").
* **Byes** score zero; each week's score follows the measured outcome shape.

Graded on replayed seasons (``streamer.roster.ros_backtest``,
``scripts/fit_ros.py``): every rostered player at weeks 3-10 of 2022-2025,
projected by the production code on the games before that week, simulated to
week 17 and scored against what holding him returned. Four calibrations came
out of it, each fitted on two seasons and checked on the other two:

* **On a reserve list, most players are gone**: 63% never played again that
  season; the rest took about four games. The old rule (back after four)
  had them worth 1.3-1.4 points a team game too much.
* **The absence hazard reads the projection**, scaled by level: fringe
  players miss twice as often as their injury rate says (roles and roster
  spots vanish), stars rarely miss. Reading the hidden true level instead
  gave a star drawn below his number a backup's absence rate.
* **The persistent error is multiplicative** (a level cannot go below zero,
  so a normal error floored there lifted a low player's average), with a
  per-position, per-level scale -- a star's outlook is narrower than
  sqrt(level) said, a fringe back's wider.
* **A per-position, per-level offset** so a simulated player scores per game
  what players like him did.

Average miss on rest-of-season points per team game fell 9-10% on the
held-out seasons (2.76 to 2.48, 2.64 to 2.40), bias from +0.34/+0.45 to
-0.17/+0.08.

**What a manager sees** decides what holding similar players is worth: you
can only start the better one if you can tell which he is. Lineups and
claims read a player through a lens fitted to how our real projection
behaved (DECISIONS.md, "Form that fades, and a read that lags"):

* the persistent error is sized to the spread of points per game played,
  not per team game, so early form lasts as long as it really did;
* a read after k games carries k / (k + LEARN_GAMES) of what they showed,
  the luck of those games included;
* only a share of a player's real change shows (``visibility``, about a
  third; RB 0.46), and the read also moves on its own noise
  (``projection_noise``), fading at the projection's 2.5-game half-life.

Fitted that way, a second quarterback of the same standing is worth what
it was on 2022-2025 (+0.6 a week, not +2.1), and a third +0.25.
"""

from __future__ import annotations

import re
import zlib
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.special import ndtr

from ..league.model import LONG_TERM_OUT_STATUSES, OUT_STATUSES, PlayerRow
from ..teams import normalize_team
from . import level_calibration, outcome, return_model

SKILL = ("QB", "RB", "WR", "TE")

#: Games of evidence at which a manager has learned half of how wrong the
#: preseason-style projection was about a player (the production projection
#: moves volume on a 2.5-game half-life and anchors to ~17 games).
LEARN_GAMES = 4.0

#: Week-to-week persistence of the projection's own noise -- moves in what a
#: manager sees that are not moves in the player -- matching the production
#: projection's 2.5-game half-life on recent volume.
PROJECTION_NOISE_PERSIST = 0.5 ** (1 / 2.5)

#: Share of a missing lead's opportunity gap the next man up inherits, on
#: average (the config's ``roster.next_man_up`` overrides).
TAKEOVER = {"RB": 0.55, "QB": 0.60, "TE": 0.35}
#: Spread of that share from one absence to the next, beyond game noise.
TAKEOVER_SD = {"RB": 0.80, "QB": 0.50, "TE": 0.45}
#: Bounds on a drawn share: a third man can take some of the backup's own
#: work, and a backup can out-touch the man he replaced, but not by much.
SHARE_RANGE = (-0.3, 1.3)
#: Share of his takeover the next man up keeps once the lead is back.
KEPT = 0.26
#: A backup quarterback's points a game while the starter is out: from his
#: own level and his team's implied points, not the starter's (2021-2025, 125
#: absences of an established starter, each season held out: better than a
#: share of the gap overall, RMSE 6.48 -> 5.92 points a game, and in 4 of 5
#: seasons; the starter's level added nothing once the team's implied points
#: were known). DECISIONS.md, "A backup quarterback plays to his offence".
QB_HEIR = {"a": -2.03, "own": 0.233, "implied": 0.756}
#: The team's implied points when this week's line is not known.
QB_HEIR_IMPLIED = 21.5


def qb_heir_share(heir: PlayerRow, heir_level: float, lead_level: float) -> float:
    """The share of the gap to his starter a backup quarterback is drawn
    around, set so his level while the starter is out is what
    :data:`QB_HEIR` predicts from his own level and his team's implied points."""
    from .projections import IMPLIED

    gap = float(lead_level) - float(heir_level)
    if gap <= 0.5:
        return 0.0
    implied = float(IMPLIED.get(heir.team, QB_HEIR_IMPLIED)) if heir.team else QB_HEIR_IMPLIED
    target = QB_HEIR["a"] + QB_HEIR["own"] * float(heir_level) + QB_HEIR["implied"] * implied
    return float(np.clip((target - float(heir_level)) / gap, *SHARE_RANGE))

#: Veterans signed in season after weeks on no roster, 2022-2025 (17): the
#: share who played that season, and how many weeks after signing the 13
#: who did played their first game (0, 1, 2, ... weeks). Prices a free agent
#: the news has close to signing (``PlayerRow.signing_odds``).
PLAYS_AFTER_SIGNING = 13 / 17
DEBUT_WAIT = (5, 3, 0, 0, 1, 0, 1, 2, 0, 1)
#: Of the 17, those who did not play that season.
NEVER_AFTER_SIGNING = 4


def after_signing(weeks: int = 0) -> tuple[float, tuple[int, ...]]:
    """His chance of playing this season and the wait for his first game
    (weeks, as counts), ``weeks`` after he signed without playing: only the
    measured signings still waiting by then. A week without a debut moves him
    toward the four who never played (13/17 at signing, 8/12 a week on)."""
    tail = tuple(DEBUT_WAIT[max(int(weeks), 0):])
    n = sum(tail)
    return (n / (n + NEVER_AFTER_SIGNING) if n else 0.0), (tail if n else (1,))


def signing_delays(since: int, lag: int, current_game: bool, curve=None):
    """Team games to sit. The current week is always out, but a bye costs no game.
    ``curve``: the wait from a live listing (``roster.signing_landing``), else the 17 cases'."""
    weights = np.asarray(curve if curve is not None else after_signing(since)[1], dtype=float)
    delays = np.maximum(lag + np.arange(len(weights)), int(current_game))
    return delays, weights / weights.sum()


def _signing_bye(p, week, byes):
    if p.signing_odds is not None and p.signing_games is not None:
        return week not in p.signing_games
    return week in byes.get(p.signing_team or p.team, set())


@dataclass
class Futures:
    """Simulated weekly scores: ``scores[sim, player, week]``, plus the
    per-game level a manager would *see* each week (0 when out) -- what
    lineup and claim decisions are made on, which lags the true level."""

    player_ids: list[str]
    weeks: list[int]
    scores: np.ndarray
    levels: np.ndarray        # the projection a manager would see that week (0 when out)
    played: np.ndarray | None = None   # whether he played that week (not out, not on bye)

    def index(self, player_id: str) -> int:
        return self.player_ids.index(player_id)


def _params() -> dict:
    return outcome.load().get("futures", {})


def _hazard(pos: str, level: np.ndarray, conf: dict) -> np.ndarray:
    edges = conf.get("hazard_levels", [8.0, 12.0, 16.0])
    idx = np.digitize(level, edges)
    table = conf.get("hazard", {})
    base = np.array([table.get(f"{pos}|{i}", table.get(f"{pos}|1", 0.08)) for i in range(len(edges) + 1)])
    scale = conf.get("hazard_scale")
    if scale:
        # Fitted to how often players at each level actually played the
        # rest of the season (fringe players lose roles and get cut; stars
        # rarely miss), replacing one flat scale for every level.
        mult = np.asarray(scale["scale"], dtype=float)[np.digitize(level, scale["levels"])]
        return np.minimum(base[idx] * mult, 0.95)
    return base[idx] * float(conf.get("absence_scale", 1.2))


def hazard_history_inputs(played: int, team_games: int, prev_games: int | None) -> dict[str, float]:
    """What a player's record says about his next absence: the share of his
    team's games he has missed this season, the share of last season he
    missed, and no games last season at all."""
    return {"missed_share": 1.0 - min(played / team_games, 1.0) if team_games else 0.0,
            "prev_missed": min(max((17 - prev_games) / 17, 0.0), 1.0) if prev_games is not None else 0.0,
            "no_prev": float(prev_games is None)}


def hazard_mult(p: PlayerRow, played: int, team_games: int, prev_games: int | None, conf: dict) -> float | None:
    """How much higher (or lower) than others' at his position and level a
    player's odds of starting a new absence are, from his record (``hazard_history``, fitted
    by ``scripts/fit_hazard_history.py``): a player who has missed games this
    season or last misses more. Age said nothing once the level was known.
    None -- no adjustment -- without a fit or outside its positions (not
    quarterbacks: a backup made to sit more never gets a starter's upside,
    and their bands narrowed)."""
    hh = conf.get("hazard_history")
    if not hh or p.position not in hh.get("positions", SKILL):
        return None
    x = hazard_history_inputs(played, team_games, prev_games)
    eta = sum(float(hh["coef"][k]) * v for k, v in x.items()) - float(hh["centre"])
    lo, hi = hh.get("clip", [0.5, 3.0])
    return float(np.clip(np.exp(eta), lo, hi))


def season_loss_inputs(p: PlayerRow, played: int, team_games: int, prev_games: int | None) -> dict[str, float]:
    """What says a player is about to lose his season, as a manager can see
    it now (``scripts/fit_season_loss.py`` fits on exactly these): the share
    of his team's games he has played, none at all, the games in a row he
    has missed, the share of last season he missed or no games in it, his
    place on the depth chart, his position and his season value."""
    m = re.search(r"(\d+)$", p.role or "")
    rank = min(max(int(m.group(1)) if m else 1, 1), 5) - 1
    level = level_calibration.season_level(p)
    return {"avail": min(played / team_games, 1.0) if team_games else 0.0, "no_games": float(played == 0),
            "games_missed": float(min(max(p.games_missed or 0, 0), 4)),
            "prev_missed": min(max((17 - prev_games) / 17, 0.0), 1.0) if prev_games is not None else 0.0,
            "no_prev": float(prev_games is None), "rank": float(rank),
            "TE": float(p.position == "TE"), "QB": float(p.position == "QB"), "RB": float(p.position == "RB"),
            "log_level": float(np.log1p(max(level, 0.0)))}


def season_loss_applies(p: PlayerRow, team_games: int) -> bool:
    """Read for healthy and questionable skill players once his team has
    played two games; one out or doubtful has his absence drawn from his
    tag, and a bye is not an absence."""
    return p.position in SKILL and team_games >= 2 and not (
        p.status in OUT_STATUSES or p.status in ("D", "DOUBTFUL"))


def season_loss(p: PlayerRow, played: int, team_games: int, prev_games: int | None,
                conf: dict) -> float | None:
    """Chance an absence that starts from here ends his season: the base
    share scaled by his :func:`season_loss_inputs` (a logistic on "plays
    under half of his team's remaining games", over what the simulator with
    the base share already expected), centred so the base share holds on
    average, capped. None -- the base share -- where it does not apply."""
    sl = conf.get("season_loss")
    if not sl or not season_loss_applies(p, team_games):
        return None
    c = sl["coef"]
    x = season_loss_inputs(p, played, team_games, prev_games)
    eta = sum(float(c[k]) * v for k, v in x.items()) - float(sl["centre"])
    return float(min(float(sl["base"]) * np.exp(eta), float(sl.get("cap", 0.9))))


def _durations(pos: str, n: int, rng: np.random.Generator, conf: dict, already: int = 0) -> np.ndarray:
    """Games an absence lasts (from its start), or -- for one that has
    already run ``already`` games -- the games still to go: the measured
    lengths conditioned on lasting longer than that. Half of all absences
    last one game, but one that has already run three is a long one."""
    pmf = np.asarray(conf.get("duration", {}).get(pos) or [0.45, 0.19, 0.11, 0.08, 0.05, 0.04, 0.03, 0.05])
    pmf = pmf / pmf.sum()
    # The last bucket is "8 or more": spread it over the rest of a season.
    full = np.concatenate([pmf[:-1], np.full(8, pmf[-1] / 8)])
    lengths = np.arange(1, len(full) + 1)
    if already > 0:
        full = np.where(lengths > already, full, 0.0)
        if full.sum() <= 0:                  # out longer than any measured absence
            return rng.integers(1, 9, size=n)
    d = rng.choice(lengths, size=n, p=full / full.sum())
    return d - already


#: Games left "out" for a player who does not come back this season.
GONE = 99


def ir_gone(ir: dict, level: float, missed: int) -> float:
    """Chance a player on a reserve list does not play again this season, by
    his season value and how many games in a row he has already missed."""
    li = int(np.digitize(level, ir.get("levels", [6.0, 12.0])))
    mi = int(np.digitize(missed, ir.get("missed", [3, 6])))
    return float(ir["gone"][li][mi])


def _modelled(p: PlayerRow, n: int, rng: np.random.Generator, week: int | None, ahead: list[int] | None,
              status: str | None = None) -> np.ndarray | None:
    """Games still to miss, from the return model (:mod:`return_model`: the
    injury report's own record of who came back when), for a skill player
    whose report was read (``injury_ctx``). None: not available, and the
    measured absence lengths are drawn as before."""
    if getattr(p, "injury_ctx", None) is None or p.position not in SKILL or week is None or ahead is None \
            or return_model.load() is None:
        return None
    c, targets, certain = return_model.checkpoint(p, week, ahead, status=status)
    extra = return_model.draw(c, targets, n, rng)
    return np.where(extra >= GONE, GONE, extra + certain)


def _initial_absence(p: PlayerRow, n: int, rng: np.random.Generator, conf: dict, week: int | None = None,
                     ahead: list[int] | None = None) -> np.ndarray:
    """Games still to miss from today's status, given how many of his team's
    games in a row he has already missed. ``week`` and ``ahead`` (this week,
    and his team's games from it on) let the return model answer where it can."""
    pos = p.position if p.position in SKILL else "WR"
    already = int(getattr(p, "games_missed", 0) or 0)
    odds = getattr(p, "signing_odds", None)
    if odds is not None:
        # On no roster, with news of a team: he plays only if he signs and
        # makes it onto the field, after the weeks to sign and the measured
        # wait for a first game.
        delays, pmf = signing_delays(p.signing_weeks, p.signing_wait, ahead is None or week in ahead,
                                     getattr(p, "signing_pmf", None))
        wait = rng.choice(delays, size=n, p=pmf)
        return np.where(rng.random(n) < float(odds), wait, GONE)
    if p.status in LONG_TERM_OUT_STATUSES:
        got = _modelled(p, n, rng, week, ahead)
        if got is not None:
            return got
        ir = conf.get("ir")
        if ir:
            # Measured from every player on a reserve list at a checkpoint,
            # 2022-2025: most never play again that season, and the ones who
            # do take about four games (see DECISIONS.md, "Rest of season,
            # graded").
            level = level_calibration.season_level(p)
            gone = rng.random(n) < ir_gone(ir, level, already)
            pmf = np.asarray(ir["wait"], dtype=float)           # games he misses: 0, 1, 2, ...
            wait = rng.choice(np.arange(len(pmf)), size=n, p=pmf / pmf.sum())
            return np.where(gone, GONE, wait)
        return np.maximum(_durations(pos, n, rng, conf, already), 4)
    if p.on_bye and p.status not in OUT_STATUSES:
        # A bye is not an absence: the bye week is skipped by ``byes`` and he
        # plays the next one. (His chance to play this week reads 0, which
        # once drew an injury's worth of missed games for everyone on bye.)
        # A player tagged out on his bye is hurt all the same: his absence is
        # still drawn, from the games he has already missed.
        return np.zeros(n, int)
    if p.is_out:
        got = _modelled(p, n, rng, week, ahead)
        return got if got is not None else _durations(pos, n, rng, conf, already)
    q = p.play_probability if p.play_probability is not None else 1.0
    if q < 1.0:
        sits = rng.random(n) >= q
        got = _modelled(p, n, rng, week, ahead, status="D" if p.status in ("D", "DOUBTFUL") else "Q")
        return np.where(sits, got if got is not None else _durations(pos, n, rng, conf, already), 0)
    return np.zeros(n, int)


def _by_level(table: dict | None, positions: list[str], base: np.ndarray) -> np.ndarray:
    """Per player: the table's value for his position at his level (0 where
    the table has none)."""
    if not table:
        return np.zeros(len(base))
    idx = np.digitize(base, table["levels"])
    return np.array([float(table[pos][i]) if pos in table else 0.0 for pos, i in zip(positions, idx)])


def _scale_by_level(table: dict | None, base: np.ndarray, positions: list[str] | None = None) -> np.ndarray:
    """Per player: the table's multiplier at his level -- his position's row
    where it has one, else the shared ``scale``."""
    if not table:
        return np.ones(len(base))
    idx = np.digitize(base, table["levels"])
    shared = table.get("scale")
    out = []
    for j, i in enumerate(idx):
        row = table.get(positions[j]) if positions else None
        row = row if row is not None else shared
        out.append(float(row[i]) if row is not None else 1.0)
    return np.asarray(out)


def _takeover(heir: PlayerRow, take: dict[str, float]) -> float:
    """The share of the lead's work this next man up is expected to take: his
    own, from how much of the position's other snaps he has had (depth.py),
    else the position's."""
    own = getattr(heir, "takeover_share", None)
    return float(own) if own is not None else float(take.get(heir.position, 0.0))


def _if_plays(p: PlayerRow) -> float | None:
    """This week's projection given he plays (the platform folds a
    questionable tag in as a mixture; the simulation flips that coin
    itself). None when he is out, on a bye, or has no projection."""
    q = float(p.play_probability if p.play_probability is not None else 1.0)
    if p.projection is None or p.is_out or q <= 0.0:
        return None
    return float(p.projection) / q if q < 1.0 else float(p.projection)


def _chance_out(p: PlayerRow) -> float:
    """Chance he misses the week in progress, as :func:`_initial_absence` draws it."""
    if p.status in LONG_TERM_OUT_STATUSES or (p.is_out and not p.on_bye):
        return 1.0
    return 1.0 - float(p.play_probability if p.play_probability is not None else 1.0)


def _this_week(players: list[PlayerRow], base: np.ndarray, heir_of: dict[int, int],
               take: dict[str, float], share_of: dict[int, float] | None = None) -> np.ndarray:
    """Per player: this week's projection (if he plays) less what the
    simulation would expect of him this week from his season level -- the
    offset that makes the week in progress play at this week's numbers. For
    a next man up, the expected share of his absent lead's work is part of
    the simulation's side, so it is not counted twice."""
    out = np.zeros(len(players))
    for j, p in enumerate(players):
        week = _if_plays(p)
        if week is None:
            continue
        expect = float(base[j])
        if j in heir_of:
            lead = heir_of[j]
            share = (share_of or {}).get(j, _takeover(p, take))
            expect += (_chance_out(players[lead]) * share * max(float(base[lead]) - float(base[j]), 0.0))
        out[j] = week - expect
    return out


@lru_cache(maxsize=4096)
def _game_factor(members: tuple[tuple[bool, str], ...]) -> np.ndarray:
    """Cholesky factor of one NFL game's score correlations: ``members`` are
    (which side, role) per player, priced from the residual correlations in
    outcome_model.json -- teammates by role (a quarterback and his WR1), the
    two sides by role (a quarterback and the defence facing him) -- and
    repaired to the nearest valid matrix where the pairs do not add up."""
    n = len(members)
    corr = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n):
            (si, ri), (sj, rj) = members[i], members[j]
            corr[i, j] = corr[j, i] = outcome.correlation(si == sj, ri, rj)
    w, v = np.linalg.eigh(corr)
    if w.min() < 1e-6:
        corr = (v * np.clip(w, 1e-6, None)) @ v.T
        d = np.sqrt(np.diag(corr))
        corr = corr / np.outer(d, d)
    return np.linalg.cholesky(corr)


def game_groups(players: list[PlayerRow], week: int,
                opponents: dict[str, dict[int, str]]) -> list[tuple[list[int], np.ndarray]]:
    """This week's NFL games among ``players``: (indices, Cholesky factor)
    for each game with two or more players the correlation table knows.
    ``opponents`` is keyed on normalised team abbreviations."""
    games: dict[tuple[str, str], list[tuple[int, bool, str]]] = {}
    for j, p in enumerate(players):
        role = outcome.canonical_role(p.role or "") if p.team else ""
        team = normalize_team(p.team) if role else None
        opp = opponents.get(team, {}).get(week) if team else None
        if not opp:
            continue
        key = tuple(sorted((team, opp)))
        games.setdefault(key, []).append((j, team == key[0], role))
    out = []
    for members in games.values():
        if len(members) >= 2:
            # In id order, so a game's draws go to the same players whatever
            # order the list is in.
            members.sort(key=lambda m: str(players[m[0]].player_id))
            out.append(([m[0] for m in members], _game_factor(tuple((m[1], m[2]) for m in members))))
    return out


#: One independent stream per player and purpose, keyed on who he is: the
#: same player gets the same draws whatever else is in the league, so two
#: refreshes (or two rosters in the same refresh) differ only where their
#: inputs do (common random numbers). Separate purposes keep, say, a change
#: in his injury odds from reshuffling his weekly scores.
STREAMS = ("level", "absence", "role", "score", "walk", "shade", "takeover")


def _streams(seed: int, player_id: object) -> dict[str, np.random.Generator]:
    key = zlib.crc32(str(player_id).encode())
    return {name: np.random.default_rng([int(seed), key, i]) for i, name in enumerate(STREAMS)}


def _game_rng(seed: int, week: int, ids: list[str]) -> np.random.Generator:
    """The draws that tie one NFL game's players together, keyed on the game
    (its week and who is in it), not on the order of the player list."""
    return np.random.default_rng([int(seed), int(week), zlib.crc32("|".join(sorted(map(str, ids))).encode())])


def simulate(
    players: list[PlayerRow],
    weeks: list[int],
    byes: dict[str, set[int]],
    n_sims: int = 2000,
    seed: int = 17,
    heirs: Iterable[tuple[str, str]] = (),
    current: int = 0,
    takeover: dict[str, float] | None = None,
    takeover_sd: dict[str, float] | None = None,
    kept: float | None = None,
    opponents: dict[str, dict[int, str]] | None = None,
) -> Futures:
    """Simulate every player's next ``weeks``.

    ``heirs`` pairs (lead id, next-man-up id) on the same NFL team: while the
    lead is out, the heir's level gains a share of the gap between them,
    drawn for each absence around ``takeover`` with spread ``takeover_sd``;
    when the lead is back, the heir keeps ``kept`` of what he took and the
    lead loses it. The heir's ``inherited_ros`` -- the absence already priced
    into his season value -- is taken back out, since it is played out here.
    ``opponents`` (NFL team -> week -> opponent) links the players in each
    game: their weekly luck is drawn together through the fitted residual
    correlations by role (:func:`game_groups`), so a quarterback's big week
    is his receivers' too and the defence facing him has a bad one. Without
    it each player's week is drawn on its own.
    ``current`` is the index of the week in progress, whose final scores
    are facts (earlier weeks are ones the platform has not counted yet). That
    week plays at each player's projection *for it* -- his matchup, the
    platform's and the betting market's numbers, a starter ahead of him out
    -- rather than his season level: a back starting this week because the
    lead is out is worth his start this week, not his season average.
    """
    conf = _params()
    rs = [_streams(seed, p.player_id) for p in players]
    n_p, n_w = len(players), len(weeks)
    # Worked players first -- ``(players, sims)``, a player's seasons side by
    # side in memory -- since nearly every step is one player at a time; the
    # result is handed back as ``(sims, players, weeks)``.
    scores = np.zeros((n_w, n_p, n_sims))
    levels = np.zeros((n_w, n_p, n_sims))
    played = np.zeros((n_w, n_p, n_sims), bool)
    if not n_w:
        return Futures([p.player_id for p in players], [], scores.transpose(2, 1, 0),
                       levels.transpose(2, 1, 0), played.transpose(2, 1, 0))
    c = float(conf.get("persistent_error", 1.5))
    step_sd = conf.get("step", {})

    take = {**TAKEOVER, **(takeover or {})}
    take_sd = {**TAKEOVER_SD, **(takeover_sd or {})}
    keep = KEPT if kept is None else float(kept)
    heir_of = {players.index(next(q for q in players if q.player_id == h)): players.index(
        next(q for q in players if q.player_id == lead))
        for lead, h in heirs
        if any(q.player_id == lead for q in players) and any(q.player_id == h for q in players)}
    base = np.array([max(level_calibration.season_level(p)
                         - (float(p.inherited_ros or 0.0) if j in heir_of else 0.0), 0.0)
                     for j, p in enumerate(players)])
    # A backup quarterback plays to his offence, not to his starter's level.
    share_of = {h: qb_heir_share(players[h], base[h], base[lead]) for h, lead in heir_of.items()
                if players[h].position == "QB" and getattr(players[h], "takeover_share", None) is None}
    # Two parts to a player's level: ``walk`` -- where his projection is and
    # will move to, visible to everyone as it happens -- and ``err``, how
    # wrong today's projection is about him, which nobody sees at first and
    # which games reveal: a manager's read after k games carries
    # k / (k + LEARN_GAMES) of what those games showed -- his error plus the
    # luck of those k games, which nobody can separate from it. Scores come
    # from the true level; lineups and claims can only use the visible one.
    # Two calibrations fitted on replayed seasons (scripts/fit_ros.py): an
    # offset by position and level, so a simulated player scores per game
    # played what players like him actually did (zero floors on levels and
    # scores otherwise lift a low player's average), and a scale on the
    # persistent error by level, so the bands hold what they claim (a
    # star's outlook is narrower than sqrt(level) says).
    shift = _by_level(conf.get("level_offset"), [p.position for p in players], base)
    cs = c * _scale_by_level(conf.get("error_scale"), base, [p.position for p in players])
    start = np.maximum(base + shift, 0.0)
    walk = np.repeat(start[:, None], n_sims, axis=1)
    z = np.stack([r["level"].standard_normal(n_sims) for r in rs], axis=0) if n_p else np.zeros((0, n_sims))
    if conf.get("error_shape") == "lognormal":
        # Multiplicative, mean-preserving: a level cannot go below zero, so a
        # normal error floored at zero would raise a low player's mean.
        rel = cs / np.sqrt(np.maximum(base, 0.25))
        sig = np.sqrt(np.log1p(rel ** 2))[:, None]
        err = start[:, None] * (np.exp(sig * z - 0.5 * sig ** 2) - 1.0)
    else:
        err = (cs * np.sqrt(base))[:, None] * z
    for j, p in enumerate(players):
        if p.position not in SKILL:
            err[j] = 0.0                                # D/ST and K are streamed, not held
    seen = np.zeros((n_p, n_sims))
    luck = np.zeros((n_p, n_sims))          # summed game-to-game noise in what was seen
    # The projection's own noise: what a manager sees moves by more than the
    # player does (fitted per position on how much of a real projection move
    # held up; scripts/fit_ros.py). Zero at the start: today's projection is
    # the reference.
    noise_sd = np.array([float((conf.get("projection_noise") or {}).get(p.position, 0.0))
                         if p.position in SKILL else 0.0 for p in players])
    # How much of the change in a player a manager's read catches: the
    # projection is slow and partial, so only this share of where he has
    # really moved (drift, and what games revealed) shows (fitted per
    # position, 1 where not).
    vis_share = np.array([float((conf.get("visibility") or {}).get(p.position, 1.0)) for p in players])[:, None]
    anchor = start.copy()[:, None]
    shade = np.zeros((n_p, n_sims))
    first = weeks[min(current, len(weeks) - 1)] if weeks else None
    out_left = np.stack([_initial_absence(p, n_sims, rs[j]["absence"], conf, first,
                                          [w for w in weeks[current:] if not _signing_bye(p, w, byes)])
                         for j, p in enumerate(players)], axis=0) \
        if players else np.zeros((0, n_sims), int)
    # A return already confirmed (a suspension ending): he sits the weeks
    # before it, byes not counted, and nothing longer.
    for j, p in enumerate(players):
        back = getattr(p, "return_week", None)
        if back is not None and p.signing_odds is None:
            out_left[j] = sum(1 for w in weeks if w < int(back)
                                 and not (p.team and w in byes.get(p.team, set())))
    # A reported timeline ("expected to miss 6-10 weeks", ``reported_back``):
    # he is back in a week drawn evenly from the range, or not at all for a
    # season-ending injury. Replaces the generic draw and the reserve-list
    # table, which know nothing of the report; a confirmed return wins.
    for j, p in enumerate(players):
        rb = getattr(p, "reported_back", None)
        if p.signing_odds is not None or not rb or getattr(p, "return_week", None) is not None:
            continue
        lo, hi = int(rb[0]), int(rb[1])
        playable = np.array([not (p.team and w in byes.get(p.team, set())) for w in weeks])
        games_before = np.concatenate([[0], np.cumsum(playable)])          # games before the k-th week
        back = rs[j]["absence"].integers(lo, hi + 1, size=n_sims)
        k = np.searchsorted(np.asarray(weeks), back, side="left")        # weeks before his return week
        out_left[j] = np.where(back > weeks[-1], GONE, games_before[np.minimum(k, len(weeks))])
        ch = getattr(p, "return_chance", None)
        if ch is not None:
            # Set by hand with a chance: short of it, he misses more games, drawn as any absence is.
            miss = rs[j]["absence"].random(n_sims) >= float(ch)
            pos = p.position if p.position in SKILL else "WR"
            extra = _durations(pos, n_sims, rs[j]["absence"], conf)
            out_left[j] = np.where(miss & (out_left[j] < GONE), out_left[j] + extra, out_left[j])
    # A role that holds: in each simulated season a player keeps a lasting
    # tilt toward playing or sitting (``role_spread`` by position, a
    # mean-one lognormal on his absence hazard), tied by ``role_corr`` to how
    # wrong his projection is -- a depth player whose true level is above
    # his number is the one who earns the snaps.
    spread = conf.get("role_spread") or {}
    rho = float(conf.get("role_corr", 0.0))
    tilt = np.ones((n_p, n_sims))
    if spread:
        sig_r = np.array([float(spread.get(p.position, 0.0)) for p in players])[:, None]
        own = np.stack([r["role"].standard_normal(n_sims) for r in rs], axis=0) if n_p else np.zeros((0, n_sims))
        u = -rho * z + np.sqrt(max(1.0 - rho ** 2, 0.0)) * own
        # ``role_scale`` puts back the games the spread adds: a spread hazard
        # leaves more players playing every week than it sidelines.
        scale_r = np.array([float((conf.get("role_scale") or {}).get(p.position, 1.0)) for p in players])[:, None]
        tilt = scale_r * np.exp(sig_r * u - 0.5 * sig_r ** 2)
    # A record of missed games: his own multiplier on the odds of a new
    # absence (1 without one).
    risk = np.array([float(getattr(p, "hazard_mult", None) or 1.0) for p in players])
    share = np.zeros((n_p, n_sims))          # the heir's share of this absence
    was_out = np.zeros((n_p, n_sims), bool)
    # Against the calibrated start, so the week in progress still plays at
    # this week's projection (validated on its own) and the offset is about
    # the weeks after it.
    week_delta = _this_week(players, start, heir_of, take, share_of)

    sd0 = np.array([float(p.outcome_sd if p.outcome_sd is not None else (p.projection_sd or 6.0)) for p in players])
    # Young players' outlooks move more: a rookie's projection drifts 23%
    # wider over a month than a veteran's at the same level (measured with
    # the drift, see outcome_model.json). Their expected rise is already in
    # today's projection, so only the spread is widened here.
    youth = outcome.load().get("drift", {}).get("youth_multiplier", {})
    walk_scale = np.array([float(youth.get("rookie", 1.0)) if p.experience == 0
                           else float(youth.get("second", 1.0)) if p.experience == 1 else 1.0
                           for p in players])
    for k, week in enumerate(weeks):
        on_bye = np.array([_signing_bye(p, week, byes) for p in players])
        # A lead back from an absence: the heir keeps part of his takeover,
        # and the lead has lost it.
        for h, lead in heir_of.items():
            back = was_out[lead] & (out_left[lead] == 0)
            if back.any():
                moved = np.where(back, keep * np.maximum(share[h], 0.0)
                                 * np.maximum(walk[lead] - walk[h], 0.0), 0.0)
                walk[h] += moved
                walk[lead] -= moved
        # New absences (not on bye, not already out).
        level = np.maximum(walk + err, 0.0)
        shown = err + luck / np.maximum(seen, 1.0)
        read = walk - anchor + shown * seen / (seen + LEARN_GAMES)
        visible = np.maximum(anchor + vis_share * read + shade, 0.0)
        for j, p in enumerate(players):
            if p.position not in SKILL or on_bye[j]:
                continue
            # The hazard was measured against projections, so it reads the
            # projection (where it has drifted to), not the hidden truth: a
            # star simulated to be worse than his number is not a backup.
            risk_at = np.maximum(walk[j], 0.0) if conf.get("hazard_on") == "projection" else level[j]
            h = np.minimum(_hazard(p.position, risk_at, conf) * tilt[j], 1.0)
            tw = conf.get("this_week")
            if k == current and tw:
                # The week in progress: his tag already says whether he plays,
                # so an untagged starter-level player misses far less often
                # than the weekly rate says (2.3% against 5.6%, 2022-2025);
                # fringe players keep it (benchings). DECISIONS.md,
                # "This week's absences for players with no tag".
                h = np.where(risk_at >= float(tw["from_level"]), h * float(tw["scale"]), h)
            if risk[j] != 1.0:
                h = h * risk[j] / (1.0 - h + h * risk[j])      # on the odds, as fitted
            ra = rs[j]["absence"]
            fresh = (out_left[j] == 0) & (ra.random(n_sims) < h)
            if fresh.any():
                # Drawn for every season and picked where he got hurt, so
                # the draws a season gets do not depend on how many others did.
                dur = _durations(p.position, n_sims, ra, conf)
                # Some absences end his season (a lost job, a release, a long
                # injury): more often for the players whose season so far
                # says so (``season_loss``), the base share otherwise.
                lost = p.season_loss if getattr(p, "season_loss", None) is not None \
                    else float((conf.get("season_loss") or {}).get("base", 0.0))
                if lost > 0:
                    dur = np.where(ra.random(n_sims) < lost, GONE, dur)
                out_left[j, fresh] = dur[fresh]
        playing = (out_left == 0) & ~on_bye[:, None]
        out_now = out_left > 0
        eff, eff_vis = level.copy(), visible.copy()
        for h, lead in heir_of.items():
            pos = players[h].position
            began = out_now[lead] & ~was_out[lead]
            if began.any():
                draw = rs[h]["takeover"].normal(share_of.get(h, _takeover(players[h], take)), take_sd.get(pos, 0.0),
                                                size=n_sims)
                share[h, began] = np.clip(draw[began], *SHARE_RANGE)
            lead_out = out_now[lead]
            eff[h] = np.where(lead_out, level[h] + share[h] * np.maximum(level[lead] - level[h], 0.0),
                              level[h])
            eff_vis[h] = np.where(lead_out, visible[h] + share[h]
                                  * np.maximum(visible[lead] - visible[h], 0.0), visible[h])
        was_out = out_now
        # Who he faces this week (``schedule``: quarterbacks, backs, defences, kickers).
        for j, p in enumerate(players):
            sched = getattr(p, "schedule", None)
            if sched and k != current:
                f = sched.get(week, sched.get(str(week)))
                if f:
                    eff[j] = eff[j] * float(f)
                    eff_vis[j] = eff_vis[j] * float(f)
        if k == current:
            # The week in progress at this week's projection, not the season's.
            eff = np.maximum(eff + week_delta[:, None], 0.0)
            eff_vis = np.maximum(eff_vis + week_delta[:, None], 0.0)
        levels[k] = np.where(playing, eff_vis, 0.0)
        played[k] = playing
        finals = [j for j, p in enumerate(players) if k == current and p.actual_points is not None]
        # Each player's own luck this week, then one correlated draw per
        # game (from the game's own stream) for those in one.
        luck_u = np.stack([r["score"].random(n_sims) for r in rs], axis=0) if n_p else np.zeros((0, n_sims))
        if opponents:
            for idx, chol in game_groups(players, week, opponents):
                g = _game_rng(seed, week, [players[i].player_id for i in idx])
                luck_u[idx] = ndtr(g.standard_normal((n_sims, len(idx))) @ chol.T).T
        for j, p in enumerate(players):
            probs, zq = outcome.shape(p.position, float(base[j]))
            sd = sd0[j] * np.sqrt(np.maximum(eff[j], 1.0) / max(base[j], 1.0))
            u = luck_u[j]
            s = eff[j] + sd * np.interp(u, probs, zq)
            if p.position in SKILL:
                s = np.maximum(s, 0.0)
            scores[k, j] = np.where(playing[j], s, 0.0)
        for j in finals:
            # This week's game is over: his score is a fact.
            scores[k, j] = float(players[j].actual_points)
        # What each game showed beyond his level is read as part of it.
        luck += np.where(playing, scores[k] - eff, 0.0)
        # A game passes: absences tick down (a bye does not use one up), and
        # the true level drifts.
        out_left = np.where(on_bye[:, None], out_left, np.maximum(out_left - 1, 0))
        seen += playing
        for j, p in enumerate(players):
            if p.position in SKILL:
                walk[j] = walk[j] + float(step_sd.get(p.position, 0.95)) * walk_scale[j] \
                    * rs[j]["walk"].standard_normal(n_sims)
        if noise_sd.any():
            shade = PROJECTION_NOISE_PERSIST * shade + (noise_sd * walk_scale)[:, None] \
                * np.stack([r["shade"].standard_normal(n_sims) for r in rs], axis=0)
    return Futures(player_ids=[p.player_id for p in players], weeks=list(weeks),
                   scores=scores.transpose(2, 1, 0), levels=levels.transpose(2, 1, 0),
                   played=played.transpose(2, 1, 0))
