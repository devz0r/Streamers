"""The news read by a language model, in shadow mode."""

from __future__ import annotations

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


def test_grading_counts_a_range_right_when_he_comes_back_inside_it():
    log = pd.DataFrame([
        {"player_id": "1", "nfl_id": "a", "week": 10, "parser_lo": None, "parser_hi": None, "llm_lo": 12,
         "llm_hi": 14, "llm_season_over": False, "logged_at": "2026-11-10"},
        {"player_id": "2", "nfl_id": "b", "week": 10, "parser_lo": 11, "parser_hi": 11, "llm_lo": None,
         "llm_hi": None, "llm_season_over": True, "logged_at": "2026-11-10"},
    ])
    played = {("a", 13): True, ("b", 12): True}
    g = news_llm.grade(log, played, last_week=14)
    assert g["llm"] == {"players": 2, "covered": 2, "graded": 2, "right": 1, "mean_miss_weeks": 0.0}
    assert g["parser"]["covered"] == 1 and g["parser"]["right"] == 0     # b came back in 12, not 11
