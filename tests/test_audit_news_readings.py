from pathlib import Path

import pandas as pd


def test_participation_audit_requires_common_pregame_read_and_evidence(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from audit_news_readings import paired

    kick = pd.Timestamp("2026-12-20T18:00:00Z")
    games = {(15, "KC"): (kick, "LV", "game", True)}
    rows = []
    for pid in ["1", "2", "3", "4"]:
        for reader in ["first", "second"]:
            for minutes in [-60, 0, 30]:
                call = "yes" if (minutes >= 0 or reader == "first") else "unknown"
                rows.append(
                    dict(
                        player_id=pid,
                        team="KC",
                        week=15,
                        model=reader,
                        llm_plays=call,
                        logged_at=kick + pd.Timedelta(minutes=minutes),
                    )
                )
    rows.append(dict(rows[0], logged_at=kick - pd.Timedelta(minutes=2), llm_plays="no"))
    logs = pd.DataFrame(rows)
    roster = pd.DataFrame(
        dict(
            team="KC",
            week=15,
            espn_id=["1", "2", "3", "4"],
            pfr_id=["a", "b", "c", "d"],
            status=["ACT", "RES", "ACT", "INA"],
        )
    )
    snaps = pd.DataFrame(
        [dict(team="KC", week=15, pfr_player_id="a", offense_snaps=0, defense_snaps=0, st_snaps=1)]
    )
    out = paired(logs, games, roster, snaps, "espn", 15).set_index("reader")
    assert out.cases.eq(3).all() and out.played.eq(1).all()
    assert out.loc["first", "false_play"] == 2
    assert out.loc["second", "unknown"] == 3 and out.loc["second", "missed_play"] == 1
    assert paired(logs, games, roster, snaps.iloc[:0], "espn", 15).empty
    assert paired(logs, {}, roster, snaps, "espn", 15).empty
