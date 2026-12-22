"""The news read by a language model, in shadow mode."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pandas as pd

from streamer.data import news, news_llm
from streamer.league.model import PlayerRow, TeamRow

NOW = datetime(2026, 11, 20, 15, tzinfo=UTC)


class _Fake:
    """Stands in for the Anthropic client: counts calls, returns one reading."""

    def __init__(self, reading):
        self.calls = 0
        self.reading = reading
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def _parse(self, **kw):
        self.calls += 1
        assert kw["output_format"] is news_llm.Reading and "Drake Maye" in kw["messages"][0]["content"]
        return SimpleNamespace(stop_reason="end_turn", parsed_output=self.reading)


def _snap():
    p = PlayerRow(player_id="9", name="Drake Maye", position="QB", team="NE", status="OUT", slot="BE")
    p.reported_back = None
    me = TeamRow(team_id="0", name="Me", roster=[p], is_mine=True)
    return SimpleNamespace(season=2026, week=12, teams=[me], free_agents=[], my_team=me, _news=[],
                           all_players=lambda: [p])


def _items(*_a, **_k):
    return [{"id": 1, "type": "Rotowire", "published": "2026-11-17T12:00:00Z", "headline": "Drake Maye out indefinitely",
             "story": "Maye fractured his ankle and is out indefinitely; surgery is possible."}]


def _reading(**kw):
    base = dict(plays_this_week="no", season_over=False, no_timetable=True, back_earliest_week=None,
                back_latest_week=None, evidence="Maye is out indefinitely.")
    return news_llm.Reading(**{**base, **kw})


def test_off_without_a_key(tmp_cfg, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW) == [
        "news read by a language model: off (no ANTHROPIC_API_KEY)"]


def test_reads_logs_beside_the_parser_and_caches(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", _items)
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["claude-opus-5-5"]}
    fake = _Fake(_reading())
    lines = news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    assert fake.calls == 1 and "no timetable" in lines[0]
    news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    assert fake.calls == 1                                              # the same news: read from the cache
    df = pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG)
    assert len(df) == 1 and bool(df["llm_no_timetable"].iloc[0]) and df["parser_lo"].isna().all()


def test_a_declined_read_is_skipped(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", _items)
    fake = _Fake(None)
    fake.beta.messages.parse = lambda **kw: SimpleNamespace(stop_reason="refusal", parsed_output=None)
    lines = news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    assert "0 players" in lines[-1] and not (tmp_cfg.results_dir / news_llm.LOG).exists()


def test_each_model_reads_the_same_news_and_is_logged_separately(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", _items)
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["claude-opus-5-5", "claude-haiku-5-5"]}
    seen = []
    fake = _Fake(_reading())
    inner = fake.beta.messages.parse
    fake.beta.messages.parse = lambda **kw: (seen.append(kw), inner(**kw))[1]
    lines = news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    seen.sort(key=lambda k: k["model"], reverse=True)                   # asked together: any order
    assert fake.calls == 2 and [k["model"] for k in seen] == ["claude-opus-5-5", "claude-haiku-5-5"]
    assert "fallbacks" in seen[0] and "fallbacks" not in seen[1]        # Haiku has no server-side fallback
    df = pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG)
    assert sorted(df["model"]) == ["claude-haiku-5-5", "claude-opus-5-5"]
    assert sum("news read by" in l for l in lines) == 2
    news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    assert fake.calls == 2 and len(pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG)) == 2


def test_grading_counts_a_range_right_when_he_comes_back_inside_it():
    base = {"week": 10, "logged_at": "2026-11-10"}
    log = pd.DataFrame([
        {**base, "player_id": "1", "nfl_id": "a", "parser_lo": None, "parser_hi": None, "llm_lo": 12, "llm_hi": 14,
         "llm_season_over": False, "model": "m1"},
        {**base, "player_id": "2", "nfl_id": "b", "parser_lo": 11, "parser_hi": 11, "llm_lo": None, "llm_hi": None,
         "llm_season_over": True, "model": "m1"},
        {**base, "player_id": "1", "nfl_id": "a", "parser_lo": None, "parser_hi": None, "llm_lo": 15, "llm_hi": 16,
         "llm_season_over": False, "model": "m2"},
    ])
    played = {("a", 13): True, ("b", 12): True}
    g = news_llm.grade(log, played, last_week=14)
    assert g["m1"] == {"players": 2, "ranges": 1, "graded": 1, "right": 1, "season_over": 1, "season_over_wrong": 1,
                       "mean_miss_weeks": 0.0}                           # b's season was not over
    assert g["m2"]["ranges"] == 1 and g["m2"]["right"] == 0             # a came back in 13, not 15-16
    assert g["parser"]["ranges"] == 1 and g["parser"]["right"] == 0      # b came back in 12, not 11


def test_a_model_that_fails_from_the_start_is_given_up_after_three_tries(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", _items)
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["claude-opus-5-5"]}
    snap = _snap()
    players = [snap.my_team.roster[0]] + [PlayerRow(player_id=str(i), name=f"Q{i} Maye", position="QB", team="NE",
                                                    status="OUT", slot="BE") for i in range(10)]
    snap.all_players = lambda: players
    fake = _Fake(_reading())
    def boom(**kw):
        fake.calls += 1
        raise RuntimeError("credit balance is too low")
    fake.beta.messages.parse = boom
    news_llm.shadow(snap, tmp_cfg, {p.name.lower(): str(i) for i, p in enumerate(players)}, now=NOW, client=fake)
    assert fake.calls == 3


def test_a_signed_veteran_is_read_for_why_he_was_available_and_his_role(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", lambda *a, **k: [
        {"id": 7, "type": "Rotowire", "published": "2026-11-17T12:00:00Z", "headline": "Drake Maye signs with Patriots",
         "story": "Maye, released after foot surgery, signed to the practice squad."}])
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["claude-opus-5-5"]}
    snap = _snap()
    p = snap.my_team.roster[0]
    p.status, p.slot, p.team = "", "FA", ""                             # on no roster, but the news has him signed
    p.signing_team, p.signing_odds = "NE", 0.6
    reading = _reading(plays_this_week="unknown", no_timetable=False, why_available="injury",
                       team_role="practice_squad", role_evidence="Maye ... signed to the practice squad.")
    fake = _Fake(reading)
    news_llm.shadow(snap, tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    row = pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG).iloc[0]
    assert row["why_available"] == "injury" and row["team_role"] == "practice_squad" and bool(row["signing"])
    assert "practice squad" in row["role_evidence"]


def test_an_older_cached_answer_without_the_new_fields_still_logs(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", _items)
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["claude-opus-5-5"]}
    fake = _Fake(_reading())
    news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    cache = tmp_cfg.results_dir.parent / news_llm.CACHE
    old = json.loads(cache.read_text())
    for v in old.values():
        for k in ("why_available", "team_role", "role_evidence"):
            v.pop(k)
    cache.write_text(json.dumps(old))
    (tmp_cfg.results_dir / news_llm.LOG).unlink()
    news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    row = pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG).iloc[0]
    assert fake.calls == 1 and row["why_available"] == "not_applicable" and row["team_role"] == "not_stated"


def _outcomes():
    snaps = pd.DataFrame([dict(pfr_player_id=p, team="NE", week=13, offense_snaps=n)
                          for p, n in (("pa", 30), ("pb", 1), ("pd", 0))])
    rosters = pd.DataFrame([dict(pfr_id=f"p{x}", gsis_id=x, week=13, status=st)
                            for x, st in (("a", "ACT"), ("b", "ACT"), ("c", "INA"), ("d", "ACT"))])
    injuries = pd.DataFrame([dict(gsis_id="e", week=13, report_status="Out")])
    return news_llm.Outcomes(snaps, rosters, injuries)


def test_playing_is_a_snap_and_absence_must_be_documented():
    o = _outcomes()
    assert o.played("b", 13) is True                     # one snap and no stat line is still playing
    assert o.played("c", 13) is False and o.played("e", 13) is False
    assert o.played("d", 13) is None                     # dressed, no snap, no report: unknown, not absent


def test_only_readings_before_his_own_kickoff_of_a_finished_game_are_graded():
    kick = datetime(2026, 12, 6, 18, tzinfo=UTC)
    base = dict(nfl_id="a", week=13, team="NE", model="m1", llm_plays="yes")
    log = pd.DataFrame([{**base, "logged_at": "2026-12-06T17:59:00+00:00"},
                        {**base, "logged_at": "2026-12-06T18:30:00+00:00"},                    # game under way
                        {**base, "team": "BUF", "logged_at": "2026-12-06T12:00:00+00:00"},     # a bye
                        {**base, "team": "MIA", "logged_at": "2026-12-06T12:00:00+00:00"}])    # not final
    got = news_llm.pregame(log, {("NE", 13): kick, ("MIA", 13): kick}, _outcomes().finished)
    assert list(got["logged_at"]) == ["2026-12-06T17:59:00+00:00"]


def test_models_are_compared_on_the_same_players_at_the_same_moment():
    kick = datetime(2026, 12, 6, 18, tzinfo=UTC)
    rows = [("a", "10", "m1", "yes", ""), ("a", "10", "m2", "no", ""),
            ("a", "12", "m1", "no", ""),                                     # m2 did not read this run
            ("c", "10", "m1", "yes", "Q"), ("c", "10", "m2", "unknown", "Q"),
            ("d", "10", "m1", "yes", ""), ("d", "10", "m2", "yes", ""),      # outcome unknown
            ("e", "10", "m1", "no", "OUT")]                                  # one model only
    log = pd.DataFrame([dict(nfl_id=g, week=13, team="NE", model=m, llm_plays=p, status=st,
                             logged_at=f"2026-12-06T{h}:00:00+00:00") for g, h, m, p, st in rows])
    o = _outcomes()
    got = news_llm.grade_week(news_llm.pregame(log, {("NE", 13): kick}, o.finished), o, 13)
    assert got == {"players": 2, "ambiguous": 1, "tag": 1, "right": {"m1": 1, "m2": 1}, "pairs": {("m1", "m2"): (1, 1)}}


def test_the_second_league_reuses_the_first_leagues_answers(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", _items)
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["claude-opus-5-5"]}
    espn, yahoo = tmp_cfg.for_profile("espn"), tmp_cfg.for_profile("yahoo")
    assert espn.results_dir != yahoo.results_dir
    fake = _Fake(_reading())
    news_llm.shadow(_snap(), espn, {"drake maye": "1"}, now=NOW, client=fake)
    other = _snap()
    other.my_team.roster[0].player_id = "yahoo-77"                      # the other platform's id
    news_llm.shadow(other, yahoo, {"drake maye": "1"}, now=NOW, client=fake)
    assert fake.calls == 1
    assert pd.read_parquet(yahoo.results_dir / news_llm.LOG)["player_id"].tolist() == ["yahoo-77"]


def test_an_answer_in_a_leagues_own_older_cache_is_not_asked_again(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", _items)
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["claude-opus-5-5"]}
    tmp_cfg.results_dir.mkdir(parents=True, exist_ok=True)
    k = news_llm._key("9", _items(), "claude-opus-5-5", 12)
    (tmp_cfg.results_dir / news_llm.CACHE).write_text(json.dumps({k: _reading().model_dump()}))
    fake = _Fake(_reading())
    news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    assert fake.calls == 0 and len(pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG)) == 1


def test_questions_are_asked_together_and_each_answer_stays_with_its_player(tmp_cfg, monkeypatch):
    import threading
    import time

    monkeypatch.setattr(news, "player_items", _items)
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["m"], "max_players": 12, "parallel": 4}
    players = [PlayerRow(player_id=str(i), name=f"P{chr(97 + i)} Maye", position="QB", team="NE", status="OUT", slot="BE")
               for i in range(15)]
    snap = _snap()
    snap.all_players = lambda: players
    lock, state = threading.Lock(), {"now": 0, "most": 0, "calls": 0}

    def parse(**kw):
        with lock:
            state["now"] += 1
            state["calls"] += 1
            state["most"] = max(state["most"], state["now"])
        name = kw["messages"][0]["content"].split("Player: ")[1].split(",")[0]
        time.sleep(0.01 * (ord(name[1]) % 3))
        with lock:
            state["now"] -= 1
        return SimpleNamespace(stop_reason="end_turn", parsed_output=_reading(evidence=name))

    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))
    news_llm.shadow(snap, tmp_cfg, {p.name.lower(): p.player_id for p in players}, now=NOW, client=client)
    df = pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG)
    assert state["calls"] == 12 and 1 < state["most"] <= 4              # the cap and the limit both hold
    assert (df["name"] == df["evidence"]).all() and len(df) == 12


def test_a_model_swapped_out_midweek_does_not_block_the_grade():
    kick = datetime(2026, 12, 6, 18, tzinfo=UTC)
    log = pd.DataFrame([dict(nfl_id=g, week=13, team="NE", model=m, llm_plays="yes", status="", logged_at=f"2026-12-06T{h}:00:00+00:00")
                        for h, m in (("08", "old"), ("08", "small"), ("12", "new"), ("12", "small")) for g in ("a", "c")])
    o = _outcomes()
    got = news_llm.grade_week(news_llm.pregame(log, {("NE", 13): kick}, o.finished), o, 13)
    assert got["players"] == 2 and got["right"] == {"new": 1, "small": 1}


def test_an_answer_that_never_matched_the_schema_is_skipped(tmp_cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", _items)
    fake = _Fake(None)
    fake.beta.messages.parse = lambda **kw: SimpleNamespace(stop_reason="schema_enforcement_failed", parsed_output=None)
    lines = news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    assert "0 players" in lines[-1] and not (tmp_cfg.results_dir / news_llm.LOG).exists()


def _clock(monkeypatch, *times):
    at = iter(times)
    monkeypatch.setattr(news_llm, "_now", lambda: next(at))


def test_every_reading_is_kept_with_when_it_was_answered_and_what_it_read(tmp_cfg, monkeypatch):
    story = {"text": "Maye fractured his ankle."}
    monkeypatch.setattr(news, "player_items", lambda *a, **k: [{**_items()[0], "story": story["text"],
                                                                "lastModified": story["text"]}])
    tmp_cfg.raw.setdefault("roster", {})["news_llm"] = {"models": ["claude-opus-5-5"]}
    fake = _Fake(_reading())
    fake.beta.messages.parse = lambda **kw: SimpleNamespace(
        stop_reason="end_turn", parsed_output=fake.reading, model="claude-opus-5-5-20261001",
        usage=SimpleNamespace(input_tokens=900, output_tokens=60))
    answered = [NOW.replace(minute=1), NOW.replace(hour=20, minute=1)]
    _clock(monkeypatch, *answered)

    def run(hour):
        news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW.replace(hour=hour), client=fake)
        return pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG)

    first = run(15)
    assert first["answered_at"].iloc[0] == answered[0].isoformat() and not first["cached"].iloc[0]
    assert (first["tokens_in"].iloc[0], first["tokens_out"].iloc[0]) == (900, 60)
    again = run(17)                                   # nothing changed: no new row, only confirmed later
    assert len(again) == 1 and again["logged_at"].iloc[0] == first["logged_at"].iloc[0]
    assert again["last_seen_at"].iloc[0] == NOW.replace(hour=17).isoformat()
    story["text"] = "Maye returned to practice."
    fake.reading = _reading(plays_this_week="likely")
    later = run(20)                                   # the same day: the earlier reading stays
    assert list(later["llm_plays"]) == ["no", "likely"] and later["input_digest"].nunique() == 2
    assert list(later["answered_at"]) == [a.isoformat() for a in answered]


def test_an_answer_that_came_back_after_kickoff_is_not_graded():
    kick = datetime(2026, 12, 6, 18, tzinfo=UTC)
    log = pd.DataFrame([dict(nfl_id="a", week=13, team="NE", model=m, llm_plays="yes",
                             logged_at="2026-12-06T17:59:00+00:00", answered_at=back)
                        for m, back in (("in", "2026-12-06T17:59:30+00:00"), ("late", "2026-12-06T18:00:40+00:00"),
                                        ("old", None))])
    got = news_llm.pregame(log, {("NE", 13): kick}, _outcomes().finished)
    assert list(got["model"]) == ["in", "old"]


def test_marked_weeks_compare_what_each_model_said_at_kickoff_about_the_same_words():
    kick = datetime(2026, 12, 6, 18, tzinfo=UTC)

    def row(player, model, hour, plays, words, served=None, seen="15"):
        return dict(nfl_id=player, week=13, team="NE", model=model, llm_plays=plays, status="", input_digest=words,
                    served_model=served, logged_at=f"2026-12-06T{hour}:00:00+00:00",
                    last_seen_at=f"2026-12-06T{seen}:00:00+00:00")

    rows = [row("a", "m1", "08", "no", "x"), row("a", "m1", "12", "yes", "y"), row("a", "m2", "10", "yes", "y"),
            row("c", "m1", "12", "yes", "z"), row("c", "m2", "10", "no", "older"),   # m2 never read the newer story
            row("e", "m1", "10", "no", "w"), row("e", "m2", "10", "no", "w", served="another-model")]
    o = _outcomes()
    got = news_llm.grade_week(news_llm.pregame(pd.DataFrame(rows), {("NE", 13): kick}, o.finished), o, 13)
    assert got["players"] == 1 and got["right"] == {"m1": 1, "m2": 1}     # "a" played; m1's later "yes" counts
    assert got["different_input"] == 1 and got["stand_in"] == 1
    gone = row("a", "old", "08", "yes", "y", seen="08") | {"last_seen_at": "2026-12-03T08:00:00+00:00"}
    again = news_llm.grade_week(news_llm.pregame(pd.DataFrame([*rows, gone]), {("NE", 13): kick}, o.finished), o, 13)
    assert set(again["right"]) == {"m1", "m2"}           # a model swapped out midweek does not block the grade
