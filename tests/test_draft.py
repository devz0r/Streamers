import json

import pytest

from streamer.league import draft


def test_board():
    rows = draft.espn_rows([{"seasonId": 2026, "draftDetail": {"drafted": True, "picks": [
        dict(overallPickNumber=i, roundId=(i+1)//2, teamId=t, playerId=-i, keeper=i == 2)
        for i, t in enumerate([8, 3, 3, 8], 1)]}}], 2026)
    picks, seats = draft.validate(rows[::-1], 2, 2)
    assert seats == {"8": 1, "3": 2}
    assert picks[1]["keeper"] is True
    assert [p["seat"] for p in picks] == [1, 2, 2, 1]
    for bad in [rows[:3], rows[:3]+rows[:1], rows[:3]+[(4, 2, 8, -1, None, None)]]:
        with pytest.raises(ValueError):
            draft.validate(bad, 2, 2)
    with pytest.raises(ValueError):
        draft.espn_rows({"seasonId": 2025, "draftDetail": {}}, 2026)


def test_yahoo_table():
    html = "<table>" + "".join(
        f'<tr><td>{i}.</td><td><a data-ys-playerid="{i}">text</a></td>'
        f'<td><a href="/f1/55/{9-i}">private</a></td></tr>' for i in (1, 2)) + "</table>"
    assert not draft.yahoo_rows(html, "65", 2)
    picks, _ = draft.validate(draft.yahoo_rows(html, "55", 2), 2, 1)
    assert picks[1]["player_id"] == "2" and picks[1]["keeper"] is None
    assert "private" not in str(picks)


def test_private_archive(tmp_path):
    snap = dict(season=2026, week=1, slots={"QB": 1}, league_id="98765", synced_at="2026-09-01",
                teams=[dict(team_id=3, name="private", is_mine=True, roster=[])])
    (tmp_path/"week_1.json").write_text(json.dumps(snap))
    with pytest.raises(ValueError):
        draft.history(tmp_path, 2026, {}, league="2")
    rows = draft.history(tmp_path, 2026, {})
    assert rows[0]["short_roster_present"]
    draft.save(tmp_path/"priv", "espn", 2026, None, rows)
    path, = (tmp_path/"priv").glob("*.json")
    assert path.stat().st_mode & 0o777 == 0o600
    assert "private" not in path.read_text() and "98765" not in path.read_text()
    assert json.loads(path.read_text())["picks"] is None


def test_adp_year_and_invalid_values(monkeypatch):
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"scripts"))
    from draft_market_audit import coverage
    payload = dict(meta=dict(start_date="2025-08-01", end_date="2025-08-20"),
                   players=[dict(player_id=1, adp="nan"), dict(player_id=2, adp=5)])
    assert coverage(payload, 2025)[1] == {2: 5}
    assert coverage(payload, 2026)[1] == {}


def test_partial_revision_kept_separate(monkeypatch, tmp_path):
    snap = dict(season=2026, week=3, league_id="1", synced_at="2026-09-23", slots={"QB": 1},
                teams=[dict(team_id=8, is_mine=True, roster=[{"player_id": "55"}])])
    monkeypatch.setattr(draft, "snapshots", lambda *_: [(snap, "abc")])
    rows = draft.history(tmp_path, 2026, {"8": 1, "9": 2}, revisions=True)
    assert rows[0]["missing_teams"] == 1 and rows[0]["revision"] == "abc"
    assert not rows[0]["short_roster_present"]


def test_no_cookie_redirect(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setenv("ESPN_LEAGUE_ID", "1")

    def get(url, **kw):
        assert kw["allow_redirects"] is False
        assert kw["params"] == {"view": "mDraftDetail"}
        return SimpleNamespace(status_code=302)

    monkeypatch.setattr(draft.requests, "get", get)
    with pytest.raises(ValueError):
        draft.fetch_board("espn", 2026, 10)
