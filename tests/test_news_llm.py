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
    assert g["m1"] == {"players": 2, "covered": 2, "graded": 2, "right": 1, "mean_miss_weeks": 0.0}
    assert g["m2"]["covered"] == 1 and g["m2"]["right"] == 0            # a came back in 13, not 15-16
    assert g["parser"]["covered"] == 1 and g["parser"]["right"] == 0     # b came back in 12, not 11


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
    cache = tmp_cfg.results_dir / news_llm.CACHE
    old = json.loads(cache.read_text())
    for v in old.values():
        for k in ("why_available", "team_role", "role_evidence"):
            v.pop(k)
    cache.write_text(json.dumps(old))
    (tmp_cfg.results_dir / news_llm.LOG).unlink()
    news_llm.shadow(_snap(), tmp_cfg, {"drake maye": "1"}, now=NOW, client=fake)
    row = pd.read_parquet(tmp_cfg.results_dir / news_llm.LOG).iloc[0]
    assert fake.calls == 1 and row["why_available"] == "not_applicable" and row["team_role"] == "not_stated"
