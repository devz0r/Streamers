"""The news read by a language model, beside the phrase parser (shadow mode).

``news.timelines`` reads a return time out of the news with fixed phrases
("expected to miss 4-6 weeks", "season-ending"); it skips what it cannot
match ("out indefinitely", "at least four games", "after the bye"), and the
rest is set by hand in ``roster.manual_timelines``. This reads the same items
-- ESPN's player feed (RotoWire blurbs and ESPN headlines; never FantasyPros
text) for the same players -- with Claude, and asks for a structured answer:
does he play this week, the earliest and latest NFL week he is back, season
over, out with no timetable, and the sentence that says so.

Shadow mode: nothing in the model reads it. Each run logs both answers side
by side in ``results/<profile>/news_llm_log.parquet``, and
``scripts/grade_news_llm.py`` grades both against the week each player
actually played again. The model switches over only if this one is better.

The log keeps every distinct reading (a run that finds one unchanged only
moves its ``last_seen_at``), with when the answer came back
(``answered_at``), a fingerprint of the words read (``input_digest``), whether
it came from the cache, which model served it and the tokens it used.
Answers are cached by the news they read
(``results/news_llm_cache.json``, shared by both leagues), so an unchanged story costs
nothing on the next run. Needs ``ANTHROPIC_API_KEY`` (a GitHub Actions
secret); without it this does nothing. DECISIONS.md, "The news, read by a
language model (shadow mode)".
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Literal

import pandas as pd
from pydantic import BaseModel, Field

from ..config import Config

log = logging.getLogger(__name__)

#: Bump when the prompt or the answer's shape changes: cached answers are then asked again.
PROMPT_VERSION = 1
LOG = "news_llm_log.parquet"
CACHE = "news_llm_cache.json"
#: News items read per player, newest first.
MAX_ITEMS = 6
#: Questions in flight at once (config ``roster.news_llm.parallel``). One at a
#: time, the 160 asked when the week turned to 16 held the refresh up 7 minutes.
PARALLEL = 8
#: Asked first, before anything has worked: a setup problem fails these alone.
TRIAL = 3


class Reading(BaseModel):
    """What the news says about one player's availability."""

    plays_this_week: Literal["yes", "likely", "doubtful", "no", "unknown"] = Field(
        description="Whether he plays his team's game in the current NFL week.")
    season_over: bool = Field(description="True only if the news says his season is over (season-ending injury, "
                                           "out for the year, placed on IR with no chance to return).")
    no_timetable: bool = Field(description="True if he is out with no time given (out indefinitely, no timetable).")
    back_earliest_week: int | None = Field(
        description="The earliest NFL week number in which he plays again, counting his team's schedule given "
                    "below (a bye is not a game). Null if season_over, if there is no time to go on, or if he "
                    "is not out.")
    back_latest_week: int | None = Field(
        description="The latest NFL week number by which he is expected to play again. Null as above.")
    evidence: str = Field(description="The one sentence from the news the answer rests on, quoted exactly.")
    why_available: Literal["injury", "released", "retired", "suspension", "contract", "personal", "not_stated",
                           "not_applicable"] = Field(
        default="not_applicable",
        description="Only for a player who was without a team or was just signed or added: why the news says he "
                    "was available (injury; released or cut by his team; retired or came out of retirement; "
                    "suspension; a contract dispute or free agency; personal or off-field reasons). 'not_stated' "
                    "when the news gives no reason; 'not_applicable' when he was on his team all along.")
    team_role: Literal["starter", "rotation", "depth", "practice_squad", "not_stated"] = Field(
        default="not_stated",
        description="What the news says his role is with his current team: expected starter, part of a "
                    "rotation or committee, depth or a backup, or on the practice squad. 'not_stated' when "
                    "the news does not say.")
    role_evidence: str = Field(
        default="", description="The one sentence from the news that says why he was available or what his "
                                "role is, quoted exactly; empty if neither is stated.")


SYSTEM = (
    "You read NFL injury news for a fantasy football model and report what it says about one player's "
    "availability. Use only the news items given; do not use outside knowledge of the player or the injury. "
    "Later items replace earlier ones where they disagree. A report of time out counts from the date it was "
    "written: convert it to NFL week numbers with the team's remaining schedule given (byes are not games). "
    "When the news gives a range, keep the range; when it gives a minimum (\"at least four games\", the IR "
    "minimum), the earliest week is that minimum and the latest is your best reading of the report, not the "
    "end of the season. Do not invent a timetable: if the news gives none, say so with no_timetable. "
    "Hedged words (could, might, fears, possible) are not a timetable. "
    "For a player who was without a team or has just signed, also report why the news says he was available "
    "and what role it says he has; take both only from the items, and use not_stated when they say nothing: "
    "never guess a reason, and do not read a long wait as a reason."
)


def _key(player_id: str, items: list[dict], model: str, week: int) -> str:
    raw = json.dumps([player_id, model, week, PROMPT_VERSION,
                      [(i.get("id"), i.get("lastModified") or i.get("published")) for i in items]], sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def _shared_key(name: str, position: str, team: str, items: list[dict], model: str, week: int) -> str:
    """The same question whichever league asks it: the player by name, not by the platform's id."""
    from ..roster.players import normalize_name

    return _key("|".join((normalize_name(name), position, team)), items, model, week)


def _schedule_text(cfg: Config, season: int, team: str, week: int) -> str:
    """His team's remaining regular-season games and byes, as lines for the prompt."""
    path = cfg.raw_dir / "schedules.parquet"
    if not team or not path.exists():
        return "(schedule unavailable)"
    s = pd.read_parquet(path)
    s = s[(s["season"] == season) & (s["game_type"] == "REG") & (s["week"] >= week)]
    games = {int(r.week): str(r.gameday) for r in s.itertuples() if team in (r.home_team, r.away_team)}
    weeks = sorted(set(int(w) for w in s["week"]))
    return "\n".join(f"week {w}: {games[w]}" if w in games else f"week {w}: bye" for w in weeks)


def _items_text(items: list[dict]) -> str:
    from .news import _plain, _when

    out = []
    for it in items:
        when = _when(it)
        head = str(it.get("headline") or "")
        body = _plain(str(it.get("story") or it.get("description") or ""))
        out.append(f"[{when:%Y-%m-%d}] {head}\n{body}".strip())
    return "\n\n".join(out)


def _now() -> datetime:
    return datetime.now(UTC)


def _digest(name: str, position: str, team: str, week: int, schedule: str, items_text: str) -> str:
    """A fingerprint of the words a reader is given (all but today's date), so
    two answers are compared only when both read the same thing."""
    raw = json.dumps([PROMPT_VERSION, SYSTEM, name, position, team, week, schedule, items_text])
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def ask(client, model: str, name: str, position: str, team: str, today: datetime, week: int,
        schedule: str, items_text: str, meta: dict | None = None) -> Reading | None:
    """One player's news, read. None when the model declines or the answer is cut off.
    ``meta``: filled with when the answer came back, who served it and its tokens."""
    user = (f"Player: {name}, {position}, {team}.\nToday: {today:%Y-%m-%d}; the current NFL week is {week}.\n"
            f"His team's remaining schedule:\n{schedule}\n\nNews, newest first:\n\n{items_text}")
    resp = client.beta.messages.parse(
        model=model,
        max_tokens=8000,
        output_config={"effort": "low"},
        **({} if "haiku" in model else {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}),
        system=SYSTEM,
        messages=[{"role": "user", "content": user}],
        output_format=Reading,
    )
    if meta is not None:
        usage = getattr(resp, "usage", None)
        meta.update(answered_at=_now().isoformat(), served_model=getattr(resp, "model", None),
                    tokens_in=getattr(usage, "input_tokens", None), tokens_out=getattr(usage, "output_tokens", None))
    if resp.stop_reason in ("refusal", "max_tokens", "schema_enforcement_failed"):
        log.info("news read for %s stopped: %s", name, resp.stop_reason)
        return None
    return resp.parsed_output


def _client():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic

    return anthropic.Anthropic()


def shadow(snapshot, cfg: Config, espn_ids: dict[str, str], allow_network: bool = True,
           now: datetime | None = None, client=None) -> list[str]:
    """Read the news of every player ``news.timelines`` looks at, log it beside
    the parser's reading (``reported_back``, set by ``timelines`` just before),
    and return a line per player. Changes nothing on the snapshot."""
    conf = (cfg.raw.get("roster") or {}).get("news_llm") or {}
    if not conf.get("enabled", True) or not allow_network:
        return []
    client = client or _client()
    if client is None:
        return ["news read by a language model: off (no ANTHROPIC_API_KEY)"]
    from ..roster.players import normalize_name
    from .news import ARTICLE_DAYS, IN_GAME, PLAYER_TYPES, TIMELINE_DAYS, _when, player_items

    models = [str(m) for m in conf.get("models") or [conf.get("model", "claude-opus-5-6")]]
    cap = int(conf.get("max_players", 40))
    now = now or datetime.now(UTC)
    week = int(snapshot.week)
    # One cache for both leagues: the second reads the first's answers. Each
    # league's own older file is still read, so nothing already asked is asked again.
    cache_path = cfg.results_dir.parent / CACHE
    cache, legacy = _load_cache(cache_path), _load_cache(cfg.results_dir / CACHE)
    news_names = {normalize_name(n.name) for n in getattr(snapshot, "_news", []) if n.tag in ("out", "injury")}
    rows, lines, asked, cached, failed = [], [], Counter(), Counter(), Counter()
    reads, answers, jobs = [], {}, []
    for p in snapshot.all_players():
        signing = getattr(p, "signing_team", None) is not None      # a veteran the news has signed or close to it
        if p.position not in ("QB", "RB", "WR", "TE") or (p.unsigned and not signing):
            continue
        key = normalize_name(p.name)
        if not (signing or p.is_out or p.is_long_term_out or p.in_ir_slot or p.is_questionable or key in news_names):
            continue
        eid = espn_ids.get(key)
        if not eid:
            continue
        items = []
        for it in player_items(cfg, eid, allow_network):
            when = _when(it)
            kind = it.get("type")
            if when is None or now - when > timedelta(days=TIMELINE_DAYS) or IN_GAME.search(str(it.get("headline") or "")):
                continue
            if kind in PLAYER_TYPES or (kind == "Story" and now - when <= timedelta(days=ARTICLE_DAYS)):
                items.append(it)
        items = items[:MAX_ITEMS]
        if not items:
            continue
        sched, text = _schedule_text(cfg, int(snapshot.season), p.team or "", week), _items_text(items)
        digest = _digest(p.name, p.position, p.team or "", week, sched, text)
        for model in models:
            k = _shared_key(p.name, p.position, p.team or "", items, model, week)
            got = cache.get(k) or legacy.get(_key(str(p.player_id), items, model, week))
            if got is not None:
                cached[model] += 1
                answers[k] = cache[k] = got
            elif k not in answers and asked[model] < cap:
                asked[model] += 1
                answers[k] = None
                jobs.append((k, model, p.name, p.position, p.team or "", sched, text, digest))
            reads.append((p, model, k, signing, digest))

    def one(job):
        _k, model, name, position, team, sched, text, digest = job
        meta = {"input_digest": digest}
        try:
            r = ask(client, model, name, position, team, now, week, sched, text, meta)
            return ({**r.model_dump(), "_meta": meta} if r is not None else None), None
        except Exception as exc:  # noqa: BLE001 - a shadow read never blocks the page
            return None, exc

    dead, worked, fresh = set(), set(), set()
    size = max(int(conf.get("parallel", PARALLEL)), 1)
    with ThreadPoolExecutor(max_workers=size) as pool:
        while jobs:
            n = size if worked else min(size, TRIAL)
            batch, jobs = jobs[:n], jobs[n:]
            for job, (got, exc) in zip(batch, pool.map(one, batch)):
                k, model, name = job[:3]
                if exc is not None:
                    log.warning("news read for %s (%s) failed: %s: %s", name, model, type(exc).__name__,
                                str(getattr(exc, "message", exc))[:200])
                    failed[model] += 1
                    if failed[model] >= TRIAL and model not in worked:
                        dead.add(model)            # the first calls all fail: a setup problem, not this player
                    continue
                worked.add(model)
                if got is not None:
                    answers[k] = cache[k] = got
                    fresh.add(k)
            left = [j for j in jobs if j[1] not in dead]
            for j in jobs:
                asked[j[1]] -= j[1] in dead
            jobs = left

    for p, model, k, signing, digest in reads:
        parser = p.reported_back or [None, None]
        got = answers.get(k)
        if got is not None:
            # An answer cached before these were kept has none: it read the same news items (the cache's
            # key), and was back before this run began.
            meta = got.get("_meta") or {}
            cached_here = k not in fresh
            fresh.discard(k)                      # the other league's row is a repeat of this call
            rows.append({"season": int(snapshot.season), "week": week, "player_id": str(p.player_id),
                         "nfl_id": getattr(p, "nfl_id", None), "name": p.name, "position": p.position,
                         "team": p.team, "status": p.status, "parser_lo": parser[0], "parser_hi": parser[1],
                         "llm_plays": got["plays_this_week"], "llm_season_over": bool(got["season_over"]),
                         "llm_no_timetable": bool(got["no_timetable"]), "llm_lo": got["back_earliest_week"],
                         "llm_hi": got["back_latest_week"], "evidence": str(got["evidence"])[:300],
                         "why_available": got.get("why_available", "not_applicable"),
                         "team_role": got.get("team_role", "not_stated"),
                         "role_evidence": str(got.get("role_evidence", ""))[:300], "signing": signing,
                         "model": model, "logged_at": now.isoformat(), "answered_at": meta.get("answered_at"),
                         "input_digest": meta.get("input_digest") or digest, "cached": cached_here,
                         "served_model": meta.get("served_model"), "tokens_in": meta.get("tokens_in"),
                         "tokens_out": meta.get("tokens_out")})
            lines.append(f"{p.name} [{model}]: parser {parser[0]}-{parser[1]}; model "
                         + ("season over" if got["season_over"] else "no timetable" if got["no_timetable"]
                            else f"{got['back_earliest_week']}-{got['back_latest_week']}, plays now {got['plays_this_week']}"))
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, sort_keys=True))
        if rows:
            _record(cfg.results_dir / LOG, rows)
    except Exception as exc:  # noqa: BLE001 - a log; never block the page
        log.warning("news read log not written: %s", exc)
    for model in models:
        lines.append(f"news read by {model}: {sum(r['model'] == model for r in rows)} players "
                     f"({asked[model]} asked, {cached[model]} from the cache)")
    return lines


def _load_cache(path) -> dict:
    try:
        return json.loads(path.read_text()) if path.exists() else {}
    except (OSError, ValueError):
        return {}


#: A later run that matches a player's last row on all of these adds no row.
SAME = ("input_digest", "answered_at", "llm_plays", "llm_season_over", "llm_no_timetable", "llm_lo", "llm_hi",
        "why_available", "team_role", "signing", "status", "team", "parser_lo", "parser_hi")


def _record(path, rows: list[dict]) -> None:
    """Append each reading that differs from the player's last one by the same
    model that week; an unchanged one only moves that row's ``last_seen_at``.
    Nothing logged is ever replaced, so what was read before a kickoff stays."""
    new = pd.DataFrame(rows).assign(last_seen_at=lambda d: d["logged_at"])
    if path.exists():
        old = pd.read_parquet(path)
        for col in ("model", "last_seen_at", *SAME):
            if col not in old:
                old[col] = None
        ordered = old.sort_values("logged_at", kind="stable")
        last = {(r["player_id"], r["model"], r["week"]): (i, r)
                for i, r in zip(ordered.index, ordered.to_dict("records"))}
        add = []
        for r in new.to_dict("records"):
            key = r["player_id"], r["model"], r["week"]
            at, was = last.get(key, (None, None))
            if was is not None and all(_plain_value(was[c]) == _plain_value(r[c]) for c in SAME):
                old.at[at, "last_seen_at"] = r["logged_at"]
            else:
                add.append(r)
        new = pd.concat([old, pd.DataFrame(add)], ignore_index=True) if add else old
    new.to_parquet(path, index=False)


def _plain_value(x):
    return None if x is None or (isinstance(x, float) and pd.isna(x)) else x


# -- grading -------------------------------------------------------------
#: Platform tags read as "will not play"; questionable counts as playing.
OUT_TAGS = {"O", "OUT", "D", "DOUBTFUL", "IR", "IR-R", "INJURY_RESERVE", "PUP", "NA"}


class Outcomes:
    """Who played, from snap counts, and who is documented as not playing.

    A missing stat line is not an absence: only an offensive snap says he
    played, and only an inactive, reserve or practice-squad listing or an
    "Out" report says he did not. Anyone else is unknown (None)."""

    def __init__(self, snaps: pd.DataFrame, rosters: pd.DataFrame, injuries: pd.DataFrame):
        from ..teams import normalize_team

        ids = rosters.dropna(subset=["pfr_id"]).drop_duplicates("pfr_id").set_index("pfr_id")["gsis_id"]
        gid = snaps["pfr_player_id"].map(ids)
        self.finished = {(normalize_team(t), int(w)) for t, w in zip(snaps["team"], snaps["week"])}
        self.on_field = {(str(g), int(w)) for g, w, n in zip(gid, snaps["week"], snaps["offense_snaps"])
                         if isinstance(g, str) and n > 0}
        self.absent = {(str(g), int(w)) for g, w, st in zip(rosters["gsis_id"], rosters["week"], rosters["status"])
                       if st in ("INA", "RES", "DEV")}
        self.absent |= {(str(g), int(w)) for g, w, st in zip(injuries["gsis_id"], injuries["week"],
                                                             injuries["report_status"]) if st == "Out"}

    def played(self, nfl_id: str, week: int) -> bool | None:
        if (nfl_id, week) in self.on_field:
            return True
        return False if (nfl_id, week) in self.absent else None


def pregame(log_df: pd.DataFrame, kickoffs: dict, finished: set) -> pd.DataFrame:
    """Readings logged, and answered, before the player's own kickoff, for games
    now final. A team with no game that week (a bye) has nothing to grade."""
    from ..teams import normalize_team

    d = log_df[log_df["nfl_id"].notna()].copy()
    d["_at"] = pd.to_datetime(d["logged_at"], utc=True, format="mixed")
    # A run can start before kickoff and hear back after it: the answer's own time counts too.
    answered = pd.to_datetime(d["answered_at"] if "answered_at" in d else pd.Series(index=d.index, dtype=object),
                              utc=True, format="mixed")
    keep = []
    for team, week, at, back in zip(d["team"], d["week"], d["_at"], answered):
        key = (normalize_team(team or ""), int(week))
        kick = kickoffs.get(key)
        keep.append(key in finished and kick is not None and at < kick and (pd.isna(back) or back < kick))
    return d[keep]


#: A model whose last confirmed reading in a week is this much older than the newest was swapped out.
GONE_AFTER = timedelta(hours=24)


def _standing(d: pd.DataFrame) -> tuple[pd.DataFrame, list, dict]:
    """What each model was saying about each player at his kickoff: its last
    reading before it. Kept where every model then reading answered about the
    same words and no other model stood in for one."""
    seen = pd.to_datetime(d["last_seen_at"], utc=True, format="mixed").fillna(d["_at"])
    newest = seen.groupby(d["model"]).max()
    models = sorted(newest[newest >= newest.max() - GONE_AFTER].index)
    last = d[d["model"].isin(models)].sort_values("_at").drop_duplicates(["nfl_id", "model"], keep="last")
    served = last["served_model"] if "served_model" in last else pd.Series(None, index=last.index, dtype=object)
    stand_in = [isinstance(s, str) and not s.startswith(m) for s, m in zip(served, last["model"])]
    other = set(last.loc[stand_in, "nfl_id"])
    per = last.groupby("nfl_id").agg(models=("model", "nunique"), words=("input_digest", "nunique"),
                                     unmarked=("input_digest", lambda x: x.isna().sum()))
    same = per[(per["models"] == len(models)) & (per["words"] == 1) & (per["unmarked"] == 0)].index
    keep = [g for g in same if g not in other]
    left = {"different_input": int(len(per) - len(same)), "stand_in": int(len(same) - len(keep))}
    return last[last["nfl_id"].isin(keep)], models, left


def _same_run(d: pd.DataFrame) -> tuple[pd.DataFrame, list, dict]:
    """For weeks logged without fingerprints: each player's last run that all models were in."""
    # The models of the week's last run that two or more shared: one swapped out in the
    # middle of the week read none of the later runs, and waiting for it would leave none.
    by_run = d.groupby("_at")["model"].unique()
    shared = by_run[by_run.map(len) > 1]
    models = sorted((shared if len(shared) else by_run).iloc[-1])
    d = d[d["model"].isin(models)]
    runs = d.groupby(["nfl_id", "_at"])["model"].nunique()
    runs = runs[runs == len(models)].reset_index().sort_values("_at").drop_duplicates("nfl_id", keep="last")
    return d.merge(runs[["nfl_id", "_at"]], on=["nfl_id", "_at"]), models, {}


def grade_week(before: pd.DataFrame, outcomes: Outcomes, week: int) -> dict:
    """"Plays this week", every model on the same players: what each was saying
    at the player's kickoff, on the same words (:func:`_standing`; earlier
    weeks: :func:`_same_run`). An "unknown" is not a yes. ``pairs``: for each
    two models, how often only the first, and only the second, was right."""
    d = before[before["week"] == week]
    if d.empty:
        return {}
    marked = "input_digest" in d and d["input_digest"].notna().any()
    d, models, left = (_standing if marked else _same_run)(d)
    if d.empty:
        return {}
    said = d.pivot_table(index="nfl_id", columns="model", values="llm_plays", aggfunc="first")
    truth = pd.Series({g: outcomes.played(str(g), week) for g in said.index}, dtype=object)
    ambiguous = int(truth.isna().sum())
    truth = truth.dropna().astype(bool)
    said = said.loc[truth.index]
    tags = d.drop_duplicates("nfl_id").set_index("nfl_id")["status"].astype(str).str.upper().loc[truth.index]
    ok = {m: said[m].isin(["yes", "likely"]) == truth for m in models}
    return {"players": len(truth), "ambiguous": ambiguous, **left, "tag": int((~tags.isin(OUT_TAGS) == truth).sum()),
            "right": {m: int(ok[m].sum()) for m in models},
            "pairs": {(a, b): (int((ok[a] & ~ok[b]).sum()), int((~ok[a] & ok[b]).sum()))
                      for i, a in enumerate(models) for b in models[i + 1:]}}


def grade(log_df: pd.DataFrame, played: dict[tuple[str, int], bool], last_week: int) -> dict:
    """The parser's and each model's return times against the week each player
    next played, from the first reading each source gave him.

    Week ranges and season-over calls are counted apart: a season-over call
    is nearly always a player already on injured reserve, and adding those
    to the ranges once read as a perfect record. A range is ``right`` when he
    came back inside it, and graded once he is back or it has run out."""
    log_df = log_df.sort_values("logged_at")
    out = {"parser": _grade(log_df.drop_duplicates(["player_id"], keep="first"), "parser", played, last_week)}
    models = [m for m in log_df["model"].dropna().unique()] if "model" in log_df else []
    for m in models:
        first = log_df[log_df["model"] == m].drop_duplicates(["player_id"], keep="first")
        out[m] = _grade(first, "llm", played, last_week)
    if not models:
        out["llm"] = _grade(log_df.drop_duplicates(["player_id"], keep="first"), "llm", played, last_week)
    return out


def _grade(first: pd.DataFrame, src: str, played: dict, last_week: int) -> dict:
    ranges = right = known = over = over_wrong = 0
    miss = []
    for r in first.itertuples():
        nid = r.nfl_id
        if not nid:
            continue
        back = next((w for w in range(int(r.week), last_week + 1) if played.get((nid, w))), None)
        lo, hi = getattr(r, f"{src}_lo"), getattr(r, f"{src}_hi")
        if (src == "llm" and bool(r.llm_season_over)) or (src == "parser" and lo == 99):
            over += 1
            over_wrong += back is not None
            continue
        if lo is None or pd.isna(lo):
            continue
        ranges += 1
        lo, hi = int(lo), int(hi if hi is not None and not pd.isna(hi) else lo)
        if back is None and hi >= last_week:
            continue                                         # still out, range not over: unknown
        known += 1
        right += back is not None and lo <= back <= hi
        if back is not None:
            miss.append(back - (lo + hi) / 2)
    return {"players": int(len(first)), "ranges": ranges, "graded": known, "right": right,
            "season_over": over, "season_over_wrong": over_wrong,
            "mean_miss_weeks": float(pd.Series(miss).abs().mean()) if miss else None}
