

def test_a_week_worth_nothing_to_the_title_puts_no_weight_on_this_weeks_projection():
    """Yahoo's week-15 bye: the blend put 77% on week-15 projections."""
    from types import SimpleNamespace

    from streamer.roster.waivers import horizon_weight, week_weight

    snap = SimpleNamespace(week=15)
    assert week_weight(snap) == horizon_weight(15)                     # no season model: as before
    snap._week_values = {15: 0.0, 16: 0.04, 17: 0.05}                  # the bye
    assert week_weight(snap) == 0.0
    snap._week_values = {15: 0.03, 16: 0.04, 17: 0.05}                 # a week he plays
    assert week_weight(snap) == horizon_weight(15)
