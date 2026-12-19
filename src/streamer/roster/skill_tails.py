"""Versioned marginal forecasts for grading the lineup distribution."""
from __future__ import annotations

import numpy as np

from . import lineup, outcome


def distribution(player):
    """Integrate sample_points without consuming the lineup random stream.

    Conditional scores are a monotone piecewise linear function of a
    uniform draw. They have atoms at both clipped interpolation endpoints,
    on flat segments and at the zero floor. Sitting adds more mass at zero.
    """
    if player.locked or player.actual_points is not None or player.position not in ("QB", "RB", "WR", "TE"):
        return {}
    mean, sd, q = lineup._if_plays(player)
    if not np.isfinite([mean, sd, q]).all() or not 0 <= q <= 1:
        return {}
    if not q:
        return dict(floor15=0., ceiling85=0., boom=0., bust=1., play=0.)
    probs, z = outcome.shape(player.position, mean)
    values = mean + max(sd, 1e-6) * z
    if not np.isfinite(values).all() or (np.diff(values) < 0).any():
        return {}

    def quantile(t):
        if t <= 1 - q:
            return 0.
        return max(0., float(np.interp((t - (1 - q)) / q, probs, values)))

    def fraction_below(threshold, side):
        i = np.searchsorted(values, threshold, side=side)
        if i == 0 or i == len(values):
            return float(i > 0)
        return float(np.interp(threshold, values[i-1:i+1], probs[i-1:i+1]))

    return dict(floor15=quantile(.15), ceiling85=quantile(.85),
                boom=q * (1 - fraction_below(lineup.BIG_WEEK, "left")),
                bust=(1 - q) + q * fraction_below(5., "right"), play=q)
