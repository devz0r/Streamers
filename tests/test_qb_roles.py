import numpy as np
import pandas as pd

from scripts.grade_qb_roles import FEATURES, features, label, predict


def test_starts_skip_bye_and_ignore_current_and_later_reports():
    games = pd.DataFrame(dict(week=[1, 3, 4], team="SEA", starter=["a", "b", "b"]))
    players = pd.DataFrame(dict(week=[2, 3, 3], team="SEA", pid=["a", "a", "b"],
                                forecast=[20., 10., 16.], logged_at=[1, 1, 2]))
    rows = features(players, games).set_index("pid")
    assert list(rows.week) == [3, 3]
    assert rows.loc["a", ["last", "recent", "experience", "top", "gap"]].tolist() == [1, 1, 1, 1, 10]
    assert rows.loc["b", ["last", "recent", "experience", "top", "gap"]].tolist() == [0, 0, 0, 1, 6]
    games.loc[games.week >= 3, "starter"] = "a"
    pd.testing.assert_frame_equal(rows, features(players, games).set_index("pid"))


def test_no_stat_line_can_mean_appearance_zero_or_missing_evidence():
    frame = pd.DataFrame(dict(pid=list("abcdefga"), starter="a", pfr_id=list("abc") + [None] + list("efga"),
                              offense_snaps=[50, 1, None, None, None, None, None, None],
                              coverage=[50] * 4 + [None, 50, 50, 50],
                              lines=[10] * 5 + [None, 10, 10], points=[17.] + [np.nan] * 5 + [1., 0.]))
    result = label(frame)
    assert result.valid.tolist() == [True] * 3 + [False] * 5
    assert result.role[:3].tolist() == [0, 1, 2]
    assert result.actual[:3].tolist() == [17., 0., 0.]


def test_forward_fit_excludes_target_year_and_future_outcomes():
    rows = pd.DataFrame({key: [1, 0, 0] * 3 for key in FEATURES})
    rows = rows.assign(season=np.repeat([2021, 2022, 2023], 3), valid=True,
                       forecast=[14., 8., 6.] * 3, role=[0, 1, 2] * 3, actual=[18., 2., 0.] * 3)
    result = predict(rows, 2022)
    probs = ["start", "other", "zero"]
    np.testing.assert_allclose(result[probs].sum(axis=1), 1.)
    np.testing.assert_allclose(result.estimate, result.start * result.forecast + 2 * result.other)
    np.testing.assert_allclose(result.discount, [14., 2.8, 2.1])
    rows.loc[rows.season >= 2022, ["actual", "role"]] = [100., 1]
    cols = probs + ["estimate"]
    pd.testing.assert_frame_equal(result[cols], predict(rows, 2022)[cols])
