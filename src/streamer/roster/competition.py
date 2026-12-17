"""Prospective waiver competition experiment. No production hooks."""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

from .title_moves import would_start

# Fixed natural scales. Own reduces to a flat rate in public replay.
COLUMNS = {
    "Own": (0, 1),
    "Priority": (0, 1, 2),
    "Activity": (0, 1, 3),
    "Need": (0, 1, 4),
    "Demand": (0, 1, 5, 6, 7, 8),
    "Full": tuple(range(9)),
}


@dataclass
class Window:
    pids: list
    teams: list
    ahead: np.ndarray
    features: np.ndarray
    top: np.ndarray

    def labels(self, owners):
        """Index zero is still on the wire. Own pickups and missing listings are censored."""
        index = {tid: i + 1 for i, tid in enumerate(self.teams)}
        index[None] = 0
        return np.array([index.get(owners[pid], -1) if pid in owners else -1 for pid in self.pids])


def features(snapshot, activity, previous):
    """One player by rival panel, captured before the first request."""
    me = snapshot.my_team
    rivals = [t for t in snapshot.teams if not t.is_mine]
    ranks = np.array([t.waiver_rank for t in rivals])
    if not rivals or set([*ranks, me.waiver_rank]) != set(range(1, len(rivals) + 2)):
        raise ValueError("Require known priority for each team")
    pool = [p for p in snapshot.free_agents if p.on_waivers and p.team and not p.is_long_term_out
            and p.position in ("QB", "RB", "WR", "TE")]
    if len(set(p.player_id for p in pool)) != len(pool):
        raise ValueError("Duplicate player in risk set")
    values = np.array([float(p.ros_value or 0.) for p in pool])
    x = np.empty((len(pool), len(rivals), 9))
    priority = 1. - (ranks - 1.) / len(rivals)
    rate = np.array([min(max(activity.get(t.team_id, 0.), 0.), 4.) / 2 for t in rivals])
    slots = snapshot.starting_slots
    top = []
    for i, p in enumerate(pool):
        owned = float(p.percent_owned or 0.)
        delta = owned - previous.get(p.player_id, owned)
        rank = 1 + (values > values[i]).sum()
        top.append(rank <= 10)
        x[i, :, 0] = 1.
        x[i, :, 1] = owned / 25.
        x[i, :, 2] = priority
        x[i, :, 3] = rate
        x[i, :, 4] = [would_start(p, t.roster, slots) for t in rivals]
        x[i, :, 5] = (values[i] - 8.) / 5.
        x[i, :, 6] = float(p.projection or 0.) / 5.
        x[i, :, 7] = np.clip(delta / 10., -2., 2.)
        x[i, :, 8] = np.log(rank) - 3.
    return Window([p.player_id for p in pool], [t.team_id for t in rivals], ranks < me.waiver_rank,
                  x, np.asarray(top, dtype=bool))


def _probs(x, beta):
    scores = x @ beta
    scores = np.column_stack([np.zeros(len(x)), scores])
    return scores - logsumexp(scores, axis=1, keepdims=True)


def fit(history, before, model):
    """Only observed outcomes in earlier periods. The outside alternative is no rival."""
    periods = [(w, y) for period, w, y in history if period < before]
    if not periods:
        raise ValueError("Need earlier windows")
    x = np.concatenate([w.features[y >= 0] for w, y in periods])[:, :, COLUMNS[model]]
    y = np.concatenate([y[y >= 0] for _, y in periods])
    if not len(y):
        raise ValueError("No observed outcomes")
    actual = np.eye(x.shape[1] + 1)[y]
    penalty = np.full(x.shape[2], 4.)
    penalty[0] = .01

    def loss(beta):
        logp = _probs(x, beta)
        grad = np.einsum("ij,ijk->k", (np.exp(logp) - actual)[:, 1:], x)
        return -np.sum(logp * actual) + .5 * np.sum(penalty * beta ** 2), grad + penalty * beta

    solve = minimize(loss, np.zeros(x.shape[2]), jac=True, method="L-BFGS-B",
                     options={"ftol": 1e-11, "maxiter": 400})
    if not solve.success:
        raise ArithmeticError(solve.message)
    return solve.x


def predict(window, model, beta):
    p = np.exp(_probs(window.features[:, :, COLUMNS[model]], beta))[:, 1:]
    return np.column_stack([p.sum(axis=1), p[:, window.ahead].sum(axis=1)])


def targets(window, y):
    return np.column_stack([y > 0, np.r_[False, window.ahead][y.clip(min=0)]])
