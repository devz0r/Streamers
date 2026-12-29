"""Attach sportsbook-implied points to a roster, and start the lineup they imply.

Two projections disagreeing is information. Ours leans on trailing production
and opportunity; the market's leans on everything a book knows, including
beat-reporter noise about a snap count that has not shown up in a box score
yet. Where they disagree the market is usually, though not always, right --
so the panel shows both and says which players the disagreement is about.

Props do not cover everybody. Kickers and defences are rarely posted, deep
bench players never are, and a player the books have not priced simply has no
Vegas number -- which is shown as a blank rather than a zero, because "no
market" is not "no points".
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import deadlines
from ..config import Config, get_config
from ..league.model import LeagueSnapshot, PlayerRow
from .players import normalize_name

log = logging.getLogger(__name__)


@dataclass
class VegasReport:
    """What the props pull produced, for the page and the CLI."""

    matched: int = 0
    #: Players who could start and should therefore have had a price.
    eligible: int = 0
    matched_startable: int = 0
    unmatched: list[str] = field(default_factory=list)
    events: int = 0
    credits_remaining: int | None = None
    warnings: list[str] = field(default_factory=list)
    description: str = ""
    #: Players with a stat no book posted, filled from their own games.
    filled: int = 0

    @property
    def is_usable(self) -> bool:
        return self.matched > 0


def teams_on(snapshot: LeagueSnapshot, include_opponent: bool = False) -> dict[str, int]:
    """NFL teams worth paying for props on, and how many players each is worth.

    Only players who could start for *you*: props are billed per market per
    event, the opponent's implied points are never shown, and P(win) scores
    both sides with our own projections. Players already ruled out for the
    week cost credits and change nothing. The counts let the fetch spend its
    event budget on the games holding the most of your lineup.
    """
    # Kickers and defences have no player props, so they buy nothing.
    rows = [p for p in snapshot.my_team.roster
            if not p.in_ir_slot and not p.on_bye and not p.is_out
            and p.position not in ("K", "DST")]
    if include_opponent and snapshot.opponent is not None:
        rows += list(snapshot.opponent.roster)
    out: dict[str, int] = {}
    for p in rows:
        if p.team:
            out[p.team] = out.get(p.team, 0) + 1
    return out


def attach(
    snapshot: LeagueSnapshot,
    cfg: Config | None = None,
    allow_network: bool = True,
    payload=None,
    prefetched=None,
) -> VegasReport:
    """Fetch props for the matchup's teams and attach them to the players.

    ``prefetched`` is a :class:`~streamer.data.props.PropsResult` pulled once
    for several leagues (see :func:`teams_for_all`); ``payload`` injects a raw
    payload instead of calling out, for tests.
    """
    from ..data.props import fetch_props, props_to_points

    cfg = cfg or get_config()
    report = VegasReport()
    if payload is not None:
        points = props_to_points(payload, cfg)
    elif not allow_network:
        report.warnings.append("player props skipped: --offline")
        return report
    else:
        result = prefetched if prefetched is not None else fetch_props(cfg, teams=teams_on(snapshot))
        report.events = result.events
        report.credits_remaining = result.credits_remaining
        report.warnings.extend(result.warnings)
        report.description = result.describe()
        snapshot._vegas_credits = result.credits_remaining
        if not result.is_usable:
            return report
        from ..data.props import consensus, implied_means, to_fantasy_points

        points = to_fantasy_points(consensus(implied_means(result.frame, cfg), cfg), cfg)
        try:
            kp = result.frame[result.frame["stat"] == "kicking_points"]
            log.info("kicking-points props: %d prices, %d kickers, books %s", len(kp), kp["player"].nunique(),
                     sorted(kp["bookmaker"].dropna().unique().tolist()))
        except Exception:  # noqa: BLE001 - a diagnostic
            pass

    if points.empty:
        return report
    by_name = {normalize_name(r.player): r for r in points.itertuples()}
    if payload is None:
        from ..data.sgo import without_early

        settled = {normalize_name(n) for n in without_early(result.frame)["player"].unique()}
        snapshot._early_priced = {p.player_id for p in snapshot.all_players()
                                  if normalize_name(p.name) in by_name and normalize_name(p.name) not in settled}
    everyone = list(snapshot.all_players())
    for p in everyone:
        row = by_name.get(normalize_name(p.name))
        if row is None:
            continue
        if p.position == "K":
            # His kicking-points line is not fantasy points (distance scoring):
            # kept for the kicker log, not shown or blended as Vegas points.
            if "kicking_points" in (row.stats or {}):
                p.vegas_stats, p.vegas_books = dict(row.stats), int(row.books)
            continue
        if p.position == "DST":
            continue
        p.vegas_points = float(row.vegas_points)
        p.vegas_stats = dict(row.stats)
        p.vegas_books = int(row.books)
        _own_shapes(p, cfg)
        report.matched += 1
    try:
        report.filled = complete(snapshot, cfg)
    except Exception as exc:  # noqa: BLE001 - the posted lines still stand
        log.warning("filling unposted prop markets skipped: %s", exc)
    startable = [p for p in snapshot.my_team.roster
                 if p.position not in ("K", "DST") and not p.on_bye
                 and not p.is_out and not p.in_ir_slot]
    report.eligible = len(startable)
    report.matched_startable = sum(1 for p in startable if p.vegas_points is not None)
    report.unmatched = sorted(p.name for p in startable if p.vegas_points is None)
    snapshot._vegas_report = report
    return report


def _own_shapes(p: PlayerRow, cfg: Config) -> None:
    """Swap in a stat read on his position's own shape (``stat@POS``) where
    there is one, re-scoring his Vegas points for the difference; drop the
    other positions' readings."""
    from ..data.props import SCORING_KEY

    stats = dict(p.vegas_stats or {})
    scoring = cfg._profile.get("offense_scoring") or {}
    for key in [k for k in stats if "@" in k]:
        stat, pos = key.split("@", 1)
        own = stats.pop(key)
        if pos == p.position and stat in stats:
            rate = float(scoring.get(SCORING_KEY.get(stat, ""), 0.0))
            p.vegas_points = round(float(p.vegas_points or 0.0) + (float(own) - float(stats[stat])) * rate, 2)
            stats[stat] = own
    p.vegas_stats = stats


#: The stats that make up a player's points, by position: a line a book did
#: not post is filled from his own recent games rather than counted as zero.
COMPONENTS: dict[str, tuple[str, ...]] = {
    "QB": ("passing_yards", "passing_tds", "passing_interceptions", "rushing_yards", "anytime_td"),
    "RB": ("rushing_yards", "receptions", "receiving_yards", "anytime_td"),
    "WR": ("receptions", "receiving_yards", "rushing_yards", "anytime_td"),
    "TE": ("receptions", "receiving_yards", "anytime_td"),
}
#: His recent games read for a stat no book posted.
FILL_GAMES = 8


def recent_lines(cfg: Config, season: int, games: int = FILL_GAMES) -> pd.DataFrame:
    """nflverse id -> his per-game average of every prop stat over his last
    ``games`` regular-season games (this season and last)."""
    frames = []
    for s in (season - 1, season):
        path = cfg.raw_dir / f"player_stats_{s}.parquet"
        if path.exists():
            frames.append(pd.read_parquet(path))
    if not frames:
        return pd.DataFrame()
    st = pd.concat(frames)
    if "season_type" in st.columns:
        st = st[st["season_type"] == "REG"]
    st = st.sort_values(["season", "week"]).groupby("player_id").tail(games)
    st = st.assign(anytime_td=st.get("rushing_tds", 0).fillna(0) + st.get("receiving_tds", 0).fillna(0))
    cols = [c for c in ("passing_yards", "passing_tds", "passing_interceptions", "rushing_yards", "receptions",
                        "receiving_yards", "anytime_td") if c in st.columns]
    return st.groupby("player_id")[cols].mean()


def complete(snapshot: LeagueSnapshot, cfg: Config, recent: pd.DataFrame | None = None) -> int:
    """Fill the stats no book posted for each priced player from his own
    recent games, and re-score his Vegas points on the whole line.

    A missing market used to count as zero, so a back with no receptions
    prop lost his catches and the blend read it as the market disagreeing.
    Players with no recent games to fill from keep what was posted. Returns
    how many players had a stat filled."""
    from ..data.props import SCORING_KEY

    priced = [p for p in snapshot.all_players() if p.vegas_points is not None and p.position in COMPONENTS]
    if not priced:
        return 0
    if recent is None:
        recent = recent_lines(cfg, int(snapshot.season))
    if recent is None or recent.empty:
        return 0
    scoring = cfg._profile.get("offense_scoring") or {}
    n = 0
    for p in priced:
        p.vegas_filled = []
        nid = getattr(p, "nfl_id", None)
        if nid is None or str(nid) not in recent.index:
            continue
        mine = recent.loc[str(nid)]
        stats = dict(p.vegas_stats or {})
        for stat in COMPONENTS[p.position]:
            if stat in stats or stat not in mine.index or not np.isfinite(mine[stat]):
                continue
            stats[stat] = round(float(mine[stat]), 2)
            p.vegas_filled.append(stat)
        if not p.vegas_filled:
            continue
        points = 0.0
        for stat, mean in stats.items():
            key = "rush_td" if stat == "anytime_td" else SCORING_KEY.get(stat)
            points += float(mean) * float(scoring.get(key, 0.0)) if key else 0.0
        p.vegas_stats, p.vegas_points = stats, round(points, 2)
        n += 1
    return n


def teams_for_all(snapshots: list[LeagueSnapshot]) -> dict[str, int]:
    """Combined team weights across leagues, for one shared props pull.

    Pulling per league bought the same games twice. Summing the weights means
    the event budget goes to the games holding the most of your players
    across every league you play in.
    """
    out: dict[str, int] = {}
    for snap in snapshots:
        for team, n in teams_on(snap).items():
            out[team] = out.get(team, 0) + n
    return out


def vegas_lineup(snapshot: LeagueSnapshot, cfg: Config | None = None):
    """The lineup the market's numbers would start, and what it projects.

    Falls back to our own projection for players with no posted prop, because
    a lineup that benches every kicker is not a lineup. Respects kickoffs the
    way the optimiser does: a starter whose game has begun keeps his slot, a
    benched one cannot come in, and a final score counts as scored.
    """
    from .lineup import LineupResult, best_by_key

    cfg = cfg or get_config()
    roster = [p for p in snapshot.my_team.roster if not p.in_ir_slot]
    slots = snapshot.starting_slots

    def key(p: PlayerRow) -> float:
        if p.actual_points is not None:
            return float(p.actual_points)
        if p.is_out:
            return 0.0
        if p.vegas_points is not None:
            return float(p.vegas_points)
        return float(p.pre_market_projection if p.pre_market_projection is not None
                     else (p.projection or 0.0))

    fixed: dict[str, list[PlayerRow]] = {}
    for p in roster:
        if p.locked and p.starting and p.slot in slots:
            fixed.setdefault(p.slot, []).append(p)
    free_slots = {s: n - len(fixed.get(s, [])) for s, n in slots.items()}
    free_slots = {s: n for s, n in free_slots.items() if n > 0}
    free = [p for p in roster if not p.locked]
    rest = best_by_key(free, free_slots, key) if free_slots else None
    starters = {s: list(fixed.get(s, [])) + (list(rest.starters.get(s, [])) if rest else []) for s in slots}
    total = sum(key(p) for ps in starters.values() for p in ps)
    return LineupResult(starters=starters, expected=round(total, 2), sd=0.0, win_probability=0.0)


# ---------------------------------------------------------------------------
# Blending the market into the projection
# ---------------------------------------------------------------------------
#: A consensus from fewer books is noisier: the share of the full weight a
#: player gets by how many books priced him.
BOOK_DEPTH = {1: 0.6, 2: 0.85}
#: How the Vegas number is built (logged with it): 2 = each line converted on
#: the stat's measured shape, unposted markets filled from his own games.
VEGAS_VERSION = 2


@dataclass
class WeekWeights:
    """How far this week's projection moves toward each second forecast, and
    the graded games behind each weight (below the minimum, the prior)."""

    market: float
    market_games: int = 0
    consensus: float = 0.0
    consensus_games: int = 0
    #: Position -> (market, consensus) weights, present only for a position
    #: whose own fit beat the pooled weights on held-out weeks (see
    #: :func:`_position_weights`). Empty: everyone uses the pooled pair.
    by_position: dict[str, tuple[float, float]] = field(default_factory=dict)
    #: What the held-out check found, for the run log.
    position_note: str = ""


#: A consensus projection this low says he will not play; the platform's tag
#: carries that, so it is not blended as a points forecast.
NO_PROJECTION = 0.5


def _shrunk(n: int, fitted: float, prior: float, k: float, need: int) -> float:
    return prior if n < need else (n * fitted + k * prior) / (n + k)


#: The grid of weights tried (market, consensus), market + consensus <= 1.
_GRID = [(float(a), float(b)) for a in np.linspace(0.0, 1.0, 21) for b in np.linspace(0.0, 1.0, 21)
         if a + b <= 1.0 + 1e-9]


def _fit_pair(ours, dm, dc, y, default: tuple[float, float]) -> tuple[float, float]:
    """The (market, consensus) pair on the grid with least squared error."""
    if len(y) == 0:
        return default
    best, fit = np.inf, default
    for wm, wc in _GRID:
        err = float(np.mean((ours + wm * dm + wc * dc - y) ** 2))
        if err < best:
            best, fit = err, (wm, wc)
    return fit


def _position_weights(j, dm, dc, pooled: tuple[float, float], k: float, need: int,
                      min_weeks: int = 3, margin: float = 0.001) -> tuple[dict[str, tuple[float, float]], str]:
    """Per-position weights, if they earn it.

    Each graded week is held out in turn: the pooled pair and each position's
    own pair (shrunk toward the pooled one by ``k`` games) are fitted on the
    other weeks and scored on the held-out one. Position weights are used
    only when they have lower squared error overall by ``margin`` (a share)
    over at least ``min_weeks`` graded weeks; then a position uses its own
    pair, fitted on every week and shrunk the same way, once it has ``need``
    rows. With a few weeks of logs they have been worse than the pooled pair
    (DECISIONS.md, "Blend weights by position"), so this switches itself on
    only as the logs grow.
    """
    if "position" not in j.columns:
        return {}, "no positions in the log: pooled weights"
    ours, y = j["projection"].to_numpy(float), j["fantasy_points_ppr"].to_numpy(float)
    pos, wk = j["position"].to_numpy(), (j["season"] * 100 + j["week"]).to_numpy()
    weeks = sorted(set(wk))
    if len(weeks) < min_weeks:
        return {}, f"{len(weeks)} graded weeks: pooled weights"

    def shrink(fit, n, base):
        return tuple((n * f + k * b) / (n + k) for f, b in zip(fit, base))

    se_pool = se_pos = 0.0
    for w in weeks:
        tr, te = wk != w, wk == w
        base = _fit_pair(ours[tr], dm[tr], dc[tr], y[tr], pooled)
        for q in set(pos[te]):
            m_tr, m_te = tr & (pos == q), te & (pos == q)
            own = shrink(_fit_pair(ours[m_tr], dm[m_tr], dc[m_tr], y[m_tr], base), int(m_tr.sum()), base) \
                if m_tr.any() else base
            for wm, wc, tot in ((*base, "pool"), (*own, "pos")):
                err = float(((ours[m_te] + wm * dm[m_te] + wc * dc[m_te] - y[m_te]) ** 2).sum())
                if tot == "pool":
                    se_pool += err
                else:
                    se_pos += err
    gain = 1.0 - se_pos / se_pool if se_pool > 0 else 0.0
    if gain < margin:
        return {}, f"held-out squared error by position {gain:+.2%} against pooled over {len(weeks)} weeks: pooled weights"
    out = {}
    for q in sorted(set(pos)):
        m = pos == q
        if int(m.sum()) >= need:
            out[str(q)] = shrink(_fit_pair(ours[m], dm[m], dc[m], y[m], pooled), int(m.sum()), pooled)
    return out, f"held-out squared error by position {gain:+.2%} over {len(weeks)} weeks: weights for {', '.join(out) or 'no position yet'}"


def fit_week_weights(cfg: Config, history=None) -> WeekWeights:
    """The weights this week's projection gives the betting market and the
    FantasyPros consensus projection, fitted together.

    Joins the projection log (ours before either blend, and the market's
    number) and the consensus log (their projection) to actual PPR points,
    and finds the pair minimising squared error of
    ``ours + w_m (market - ours) + w_c (consensus - ours)`` -- a source a
    player has no number from adds nothing for him -- then shrinks each
    toward its prior by its own graded games. Below each minimum the prior
    stands: there is no free archive of props or expert projections, so the
    evidence accumulates from this season's own logs.
    """
    import numpy as np
    import pandas as pd

    from ..data import fantasypros as fp

    pconf = cfg.odds.get("props") or {}
    fconf = fp.conf(cfg)
    pm, km, nm = (float(pconf.get("blend_weight_prior", 0.4)), float(pconf.get("blend_prior_games", 300)),
                  int(pconf.get("blend_min_games", 150)))
    pc, kc, nc = (float(fconf.get("week_weight_prior", 0.3)), float(fconf.get("week_prior_games", 300)),
                  int(fconf.get("week_min_games", 150)))
    prior = WeekWeights(market=pm, consensus=pc)
    frames = []
    for d in sorted({cfg.results_dir.parent / name for name in ("espn", "yahoo")} | {cfg.results_dir}):
        path = d / "skill_log.parquet"
        if path.exists():
            frames.append(deadlines.read(path, cfg))
    if not frames:
        return prior
    log_ = pd.concat(frames).dropna(subset=["projection", "nfl_id"])
    log_ = log_.drop_duplicates(["season", "week", "nfl_id"])
    if log_.empty:
        return prior
    if "vegas_points" not in log_:
        log_["vegas_points"] = np.nan
    # Vegas numbers built before the shape and fill fix ran about 1.5 a game
    # low; they do not set the market's weight (the prior stands until enough
    # rows built the new way are graded).
    old_build = log_["vegas_version"].fillna(0) < VEGAS_VERSION if "vegas_version" in log_ \
        else pd.Series(True, index=log_.index)
    log_.loc[old_build, "vegas_points"] = np.nan
    cpath = fp.log_path(cfg)
    if cpath.exists():
        c = deadlines.auxiliary(pd.read_parquet(cpath), cfg)
        if "fp_projection" in c:
            c = c.dropna(subset=["fp_projection"]).drop_duplicates(["season", "week", "nfl_id"])
            log_ = log_.merge(c[["season", "week", "nfl_id", "fp_projection"]],
                              on=["season", "week", "nfl_id"], how="left")
    if "fp_projection" not in log_:
        log_["fp_projection"] = np.nan
    if history is None:
        from .projections import load_history

        history = load_history(cfg)
    actual = history[["player_id", "season", "week", "fantasy_points_ppr"]].rename(columns={"player_id": "nfl_id"})
    j = log_.merge(actual, on=["nfl_id", "season", "week"], how="inner")
    has_m = j["vegas_points"].notna().to_numpy()
    has_c = (j["fp_projection"].notna() & (j["fp_projection"].astype(float) > NO_PROJECTION)).to_numpy()
    keep = has_m | has_c
    j, has_m, has_c = j[keep], has_m[keep], has_c[keep]
    n_m, n_c = int(has_m.sum()), int(has_c.sum())
    if n_m < nm and n_c < nc:
        return WeekWeights(pm, n_m, pc, n_c)
    ours, y = j["projection"].to_numpy(float), j["fantasy_points_ppr"].to_numpy(float)
    dm = np.where(has_m, j["vegas_points"].to_numpy(float) - ours, 0.0)
    dc = np.where(has_c, j["fp_projection"].to_numpy(float) - ours, 0.0)
    fit = _fit_pair(ours, dm, dc, y, (pm, pc))
    pooled = (_shrunk(n_m, fit[0], pm, km, nm), _shrunk(n_c, fit[1], pc, kc, nc))
    by_pos, note = _position_weights(j, dm, dc, pooled, float(pconf.get("blend_position_prior_games", 300)),
                                     int(pconf.get("blend_position_min_games", 100)))
    return WeekWeights(market=pooled[0], market_games=n_m, consensus=pooled[1], consensus_games=n_c,
                       by_position=by_pos, position_note=note)


def fit_market_weight(cfg: Config, history=None) -> tuple[float, int]:
    """The market's blend weight, and how many finished games it rests on
    (:func:`fit_week_weights`)."""
    w = fit_week_weights(cfg, history)
    return w.market, w.market_games


def fit_platform_catch_up(cfg: Config, history: pd.DataFrame | None) -> tuple[float, int]:
    """How far this week's final number moves toward the platform's own
    projection as a last step (``platform_catch_up`` in the profile; 0 where
    the profile does not have it).

    The platform's number already goes into our model's (``fit_platform_weight``),
    but the market's and the experts' numbers blended after it know nothing of
    what the platform knows, so in the final number its share is thinned. This
    is fitted on that final number: least squares of what healthy players
    scored, less our number before the step, on the platform's less ours, from
    this league's log; shrunk toward the profile's ``prior`` by
    ``platform_weight_prior_games`` of evidence, the prior alone below
    ``platform_weight_min_games``; held to 0-1. Returns (weight, graded
    player-weeks). DECISIONS.md, "Yahoo's own projection, as a last step"."""
    conf = cfg._profile.get("platform_catch_up")
    if conf is None:
        return 0.0, 0
    roster = cfg.raw.get("roster") or {}
    prior = float((conf or {}).get("prior", 0.0))
    k = float(roster.get("platform_weight_prior_games", 300))
    need = int(roster.get("platform_weight_min_games", 150))
    path = cfg.results_dir / "skill_log.parquet"
    if history is None or history.empty or not path.exists():
        return prior, 0
    log_ = deadlines.read(path, cfg)
    if not {"blended_projection", "platform_projection", "nfl_id"} <= set(log_.columns):
        return prior, 0
    base = log_["blended_projection"]
    if "pre_platform_projection" in log_.columns:
        base = log_["pre_platform_projection"].fillna(base)
    log_ = log_.assign(_base=pd.to_numeric(base, errors="coerce"),
                       _plat=pd.to_numeric(log_["platform_projection"], errors="coerce"))
    log_ = log_[(log_["status"].fillna("") == "") & (log_["_plat"] > NO_PROJECTION) & (log_["_base"] > 0)
                & log_["nfl_id"].notna()]
    actual = history[["player_id", "season", "week", "fantasy_points_ppr"]].rename(columns={"player_id": "nfl_id"})
    j = log_.merge(actual, on=["nfl_id", "season", "week"], how="inner")
    n = len(j)
    if n < need:
        return prior, n
    b, p, y = j["_base"].to_numpy(float), j["_plat"].to_numpy(float), j["fantasy_points_ppr"].to_numpy(float)
    den = float(((p - b) ** 2).sum())
    if den <= 0:
        return prior, n
    fit = float(((y - b) * (p - b)).sum()) / den
    return min(max((n * fit + k * prior) / (n + k), 0.0), 1.0), n


def blend_market(snapshot: LeagueSnapshot, cfg: Config, weight: float | None = None,
                 consensus_weight: float = 0.0,
                 by_position: dict[str, tuple[float, float]] | None = None,
                 sleeper_weight: float | None = None, platform_weight: float = 0.0) -> float:
    """Blend the second forecasts into every player's projection for this
    week: sportsbook-implied points by ``weight`` (less where few books
    priced him) and the FantasyPros consensus projection by
    ``consensus_weight``, each where the player has one; then Sleeper's
    projection as a last step, ``sleeper_weight`` of the way from the
    blended number to Sleeper's (config ``roster.sleeper_projection``); and
    after it, for a player with no injury tag, ``platform_weight`` of the way
    to the platform's own projection (:func:`fit_platform_catch_up`).

    Both assume the player suits up, so the blend is done on the
    if-he-plays number and the injury discount re-applied. Players already
    locked, out, or whom the platform has ruled out are left alone. Returns
    the market weight used.
    """
    # A failed re-blend must not reuse the last decision.
    snapshot._qb_evidence = {}
    if weight is None:
        weight, _n = fit_market_weight(cfg)
    if sleeper_weight is None:
        sleeper_weight = float(((cfg.raw.get("roster") or {}).get("sleeper_projection") or {}).get("weight", 0.0))
    for p in snapshot.all_players():
        p.pre_market_projection = p.projection
        p.market_weight = 0.0
        p.consensus_weight = 0.0
        p.sleeper_weight = 0.0
        p.pre_platform_projection = None
        p.platform_catch_up = 0.0
        if (p.projection is None or p.locked or p.is_out
                or p.play_probability <= 0 or "sits" in (p.projection_source or "")):
            continue
        w_mkt, w_con = (by_position or {}).get(p.position, (weight, consensus_weight))
        wm = w_mkt * BOOK_DEPTH.get(int(p.vegas_books or 0), 1.0) if p.vegas_points is not None else 0.0
        wc = w_con if p.fp_projection is not None and p.fp_projection > NO_PROJECTION else 0.0
        ws = sleeper_weight if p.sleeper_projection is not None and p.sleeper_projection > NO_PROJECTION else 0.0
        # Skill players only: fitted on them, and for defences and kickers the
        # step made the number worse (Yahoo 2026 weeks 3-13, held out by week:
        # D/ST RMSE 5.07 -> 5.13, K 4.69 -> 4.75; a weight fitted on them alone
        # is 0). DECISIONS.md, "Yahoo's own projection, as a last step".
        wp = (platform_weight if platform_weight > 0 and not p.status and p.platform_projection is not None
              and p.platform_projection > NO_PROJECTION and p.position not in ("DST", "K") else 0.0)
        if wm <= 0 and wc <= 0 and ws <= 0 and wp <= 0:
            continue
        q = p.play_probability if p.play_probability else 1.0
        if_plays = float(p.projection) / q
        blended = if_plays
        if wm > 0:
            blended += wm * (float(p.vegas_points) - if_plays)
        if wc > 0:
            blended += wc * (float(p.fp_projection) - if_plays)
        if ws > 0:
            blended += ws * (float(p.sleeper_projection) - blended)
        p.pre_platform_projection = round(q * blended, 2)
        if wp > 0:
            blended += wp * (float(p.platform_projection) - blended)
        p.projection = round(q * blended, 2)
        p.market_weight = round(wm, 3)
        p.consensus_weight = round(wc, 3)
        p.sleeper_weight = round(ws, 3)
        p.platform_catch_up = round(wp, 3)
    backup_quarterbacks(snapshot, cfg)
    return weight


#: A quarterback the books leave unpriced in a priced game delivered this share
#: of his final number (2026 weeks 6-14, both leagues: 26 such quarterback-weeks
#: projected 220.6 and scored 76.3; most never took a snap, a few in a muddled
#: depth chart started). Fitted on one league and scored on the other, the error
#: fell 10.21 -> 6.35 (Yahoo) and 6.89 -> 5.66 (ESPN). DECISIONS.md, "Backup
#: quarterbacks projected as starters".
BACKUP_QB_SHARE = 0.35


def backup_quarterbacks(snapshot: LeagueSnapshot, cfg: Config | None = None) -> int:
    """A quarterback with no prop line while his team's game is priced (a
    teammate has one), not named to start in the news, not first on the depth
    chart and with no injury tag is a backup: the books post passing props for
    every quarterback they expect to start (98% of those with one started; 8-12%
    of those without, in a priced game). His number this week -- the model reads
    his old games as if he starts, and Yahoo gives a backup none to correct it --
    is cut to :data:`BACKUP_QB_SHARE` of itself. His season value is left alone.
    Returns how many were cut."""
    from ..teams import normalize_team

    share = float(((cfg or get_config()).raw.get("roster") or {}).get("backup_qb_share", BACKUP_QB_SHARE))
    priced = {}
    early = getattr(snapshot, "_early_priced", None) or set()
    for player in snapshot.all_players():
        # Days ahead a book prices one quarterback before the other: a game still being posted is not a priced one.
        if player.team and player.vegas_points is not None and player.player_id not in early:
            priced.setdefault(normalize_team(player.team), set()).add(player.player_id)

    # Keep only this pass, outside the serialized league snapshot. Capture even
    # exemptions here: a teammate's own log row can be absent or overwritten.
    snapshot._qb_evidence = {}
    n = 0
    for p in snapshot.all_players():
        if p.position != "QB" or p.locked:
            continue
        team = normalize_team(p.team) if p.team else None
        sources = priced.get(team, set()) if p.team else set()
        named = getattr(p, "starter_call", "") or ""
        apply = bool(p.team and p.vegas_points is None and not p.status and sources
                     and named != "start" and p.depth_order != 1 and p.projection and p.projection > 0)
        snapshot._qb_evidence[snapshot.season, snapshot.week, p.player_id] = {
            "qb_pre_discount": p.projection,
            "qb_has_prop": p.vegas_points is not None,
            "qb_team_priced": bool(sources) if p.team else None,
            "qb_teammate_priced": bool(sources - {p.player_id}) if p.team else None,
            "qb_depth_order": p.depth_order,
            "qb_starter_call": named if named in ("start", "benched") else "",
            "qb_discount_applied": apply,
            "qb_multiplier": share if apply else 1.0,
        }
        if not apply:
            continue
        before = float(p.projection)
        p.projection = round(before * share, 2)
        if p.model_projection:
            p.model_projection = round(float(p.model_projection) * share, 2)
        p.signals.append(f"no passing props though his game is priced: the books do not expect him to start "
                         f"({before:.1f} -> {p.projection:.1f}; quarterbacks like this delivered about "
                         f"{share:.0%} of their number, 2026)")
        n += 1
    return n


def disagreements(
    snapshot: LeagueSnapshot, n: int = 3, among: set[str] | None = None
) -> list[tuple[PlayerRow, float]]:
    """Players our projection and the market disagree about most, biggest first.

    ``among`` restricts to decision-relevant players -- the ones either lineup
    would start. A three-point disagreement about the last man on the bench is
    not a thing anyone needs to read.
    """
    gaps = []
    for p in snapshot.my_team.roster:
        if p.vegas_points is None or p.projection is None or p.in_ir_slot or p.is_out:
            continue
        if among is not None and p.player_id not in among:
            continue
        ours = p.pre_market_projection if p.pre_market_projection is not None else p.projection
        gaps.append((p, float(p.vegas_points) - float(ours)))
    gaps.sort(key=lambda g: -abs(g[1]))
    return gaps[:n]


def log_projections(snapshot: LeagueSnapshot, cfg: Config, now=None) -> int:
    """Record ours, the platform's and the market's number for every skill
    player the market priced (plus everyone rostered), before kickoff.

    There is no free history of player props, so whether the market beats
    our model -- and by how much to blend them -- can only be measured going
    forward. ``results/<profile>/skill_log.parquet`` accumulates one row per
    (season, week, player), overwritten until his game kicks off; actual
    points join on later from nflverse by ``nfl_id``.
    """
    import pandas as pd

    rostered = {p.player_id for t in snapshot.teams for p in t.roster}
    rows = []

    now = deadlines.utc(now) if now is not None else pd.Timestamp.now(tz="UTC")
    limits = deadlines.capture(snapshot, cfg, now, individual=True)
    stamp = now.isoformat()
    for p in snapshot.all_players():
        game = limits.get(p.player_id)
        if not game or p.position not in ("QB", "RB", "WR", "TE") or p.projection is None:
            continue
        # Every rostered player, every free agent with props, and the rest of the
        # wire that is on a team and not out for the season: the waiver
        # projections are graded too.
        if p.vegas_points is None and p.player_id not in rostered and (
                not p.team or p.is_long_term_out or p.unsigned):
            continue
        rows.append({
            "season": snapshot.season, "week": snapshot.week, "player_id": p.player_id,
            "nfl_id": p.nfl_id, "name": p.name, "position": p.position, "team": p.team,
            "status": p.status,
            "projection": p.pre_market_projection if p.pre_market_projection is not None else p.projection,
            "blended_projection": p.projection, "market_weight": p.market_weight,
            **getattr(snapshot, "_qb_evidence", {}).get((snapshot.season, snapshot.week, p.player_id), {}),
            "consensus_weight": p.consensus_weight,
            "sleeper_projection": p.sleeper_projection, "sleeper_weight": p.sleeper_weight,
            "pre_platform_projection": (p.pre_platform_projection if p.pre_platform_projection is not None
                                        else p.projection),
            "platform_catch_up": p.platform_catch_up,
            "model_projection": p.model_projection,
            "platform_projection": p.platform_projection, "vegas_points": p.vegas_points,
            "vegas_books": p.vegas_books, "logged_at": stamp,
            "game_id": game[2], "deadline": game[0].isoformat(),
            # Which conversion built the Vegas number, and the line behind it:
            # 2 = measured shape and unposted markets filled (DECISIONS.md,
            # "Turning a prop line into a mean"); earlier rows are not used to
            # fit the market's weight.
            "vegas_version": VEGAS_VERSION if p.vegas_points is not None else None,
            "vegas_filled": ",".join(getattr(p, "vegas_filled", []) or []),
            "vegas_stats": json.dumps(p.vegas_stats or {}, sort_keys=True) if p.vegas_points is not None else "",
            "stat_projection": json.dumps(p.stat_projection, sort_keys=True) if p.stat_projection else "",
        })
    # Freeze the same marginal used for lineup draws at this snapshot.
    try:
        from .skill_tails import distribution

        players = {p.player_id: p for p in snapshot.all_players()}
        for row in rows:
            tails = distribution(players[row["player_id"]])
            row.update({"tail_v1_" + k: v for k, v in tails.items()})
    except Exception as exc:
        log.warning("Skill ranges unavailable (%s)", type(exc).__name__)
    # Research only. Never let a missing historical feed interrupt live grading.
    try:
        from . import injury_roles
        injury_roles.attach(rows, cfg, snapshot.season, snapshot.week)
    except Exception as exc:
        log.warning("Injury role comparison unavailable (%s)", type(exc).__name__)
    snapshot._skill_stamp = stamp
    return deadlines.save(cfg.results_dir / "skill_log.parquet", pd.DataFrame(rows), deadlines.SKILL, cfg, now)


def log_season_values(snapshot: LeagueSnapshot, cfg: Config, now=None) -> int:
    """Add each logged player's final season value (``ros_value``, after the
    consensus blend: the number the season simulation runs on) to this week's
    rows of the projection log, so production's own season values can be
    graded against what followed. Returns how many rows were filled."""
    import pandas as pd

    path = cfg.results_dir / "skill_log.parquet"
    if not path.exists():
        return 0
    log_ = pd.read_parquet(path)

    now = deadlines.utc(now) if now is not None else pd.Timestamp.now(tz="UTC")
    limits = deadlines.capture(snapshot, cfg, now, individual=True)
    stamp = getattr(snapshot, "_skill_stamp", None)
    if not stamp or not deadlines.utc(stamp) <= now or "deadline" not in log_:
        return 0
    ros = {p.player_id: float(p.ros_value) for p in snapshot.all_players()
           if p.ros_value is not None and p.player_id in limits}
    here = ((log_.season == snapshot.season) & (log_.week == snapshot.week)
            & log_.logged_at.eq(stamp) & log_.player_id.isin(ros)
            & (pd.to_datetime(log_.deadline, utc=True, errors="coerce", format="mixed") > now))
    if not here.any():
        return 0
    if "ros_value" not in log_:
        log_["ros_value"] = np.nan
    log_.loc[here, "ros_value"] = log_.loc[here, "player_id"].map(ros)
    log_.loc[here, "ros_logged_at"] = now.isoformat()
    log_.to_parquet(path, index=False)
    return int(here.sum())
