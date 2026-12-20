"""Research opponent model for ordinary snake drafts. Zero-based picks and seats."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import softmax, log_softmax

POSITIONS = ("QB", "RB", "WR", "TE", "DST", "K")
STAGES = ("phase", "needs", "runs")
START = np.array([1, 2, 2, 1, 1, 1])


def seat(pick, teams):
    r, i = divmod(pick, teams)
    return i if r % 2 == 0 else teams - 1 - i


def phase(pick, teams, rounds):
    r = pick // teams
    return 4 if r >= rounds - 3 else min(r // 3, 3)


def features(held, recent, stage):
    """Shared slopes limit the number of parameters fit from one room."""
    x = []
    if stage in ("needs", "runs"):
        x.extend(
            [
                held < START,
                np.minimum(held, 3),
                (held >= 1) * np.array([1, 0, 0, 1, 0, 0]),
                (held >= 1) * np.array([0, 0, 0, 0, 1, 1]),
            ]
        )
    if stage == "runs":
        x.append(recent)
    return np.stack(x, axis=-1) if x else np.empty((*held.shape, 0))


@dataclass
class Model:
    stage: str
    intercept: np.ndarray
    slopes: np.ndarray

    def probabilities(self, band, held, recent):
        return softmax(
            self.intercept[band] + features(held, recent, self.stage) @ self.slopes, axis=-1
        )


def validate(picks, teams, rounds):
    if (
        teams < 2
        or rounds < 1
        or len(picks) > teams * rounds
        or any(not isinstance(p, (int, np.integer)) or not 0 <= p < len(POSITIONS) for p in picks)
    ):
        raise ValueError("Invalid snake draft history")


def observations(picks, teams, rounds):
    validate(picks, teams, rounds)
    if len(picks) != teams * rounds:
        raise ValueError("Incomplete room")
    owned = np.zeros((teams, len(POSITIONS)), dtype=int)
    for i, p in enumerate(picks):
        t = seat(i, teams)
        yield (
            phase(i, teams, rounds),
            owned[t].copy(),
            np.bincount(picks[max(0, i - 4) : i], minlength=6),
        )
        owned[t, p] += 1


def fit(picks, teams, rounds, stage):
    return fit_rooms([(picks, teams, rounds)], stage)


def fit_rooms(rooms, stage):
    """Pool complete rooms, resetting snake order, rosters and recent picks each time."""
    if stage not in STAGES:
        raise ValueError("Unknown stage")
    blocks = []
    labels = []
    for picks, teams, rounds in rooms:
        blocks.append(tuple(map(np.array, zip(*observations(picks, teams, rounds)))))
        labels.append(np.asarray(picks))
    band, held, recent = (np.concatenate(part) for part in zip(*blocks))
    picks = np.concatenate(labels)
    x = features(held, recent, stage)
    labels = np.eye(6)[np.asarray(picks)]

    def loss(b):
        a = b[:30].reshape(5, 6)
        logits = a[band] + x @ b[30:]
        residual = softmax(logits, axis=1) - labels
        grad = np.zeros_like(a)
        np.add.at(grad, band, residual)
        penalty = np.r_[np.ones(30), np.full(x.shape[-1], 4.0)]
        value = -(labels * log_softmax(logits, axis=1)).sum() + 0.5 * (penalty * b) @ b
        return value, np.r_[grad.ravel(), np.einsum("ij,ijk->k", residual, x)] + penalty * b

    result = minimize(loss, np.zeros(30 + x.shape[-1]), jac=True, method="L-BFGS-B")
    if not result.success:
        raise ValueError("Fit did not converge")
    return Model(stage, result.x[:30].reshape(5, 6), result.x[30:])


def simulate(model, teams, rounds, prefix, stop, draws, seed):
    """Replay only observed picks then roll forward, updating each simulated roster."""
    validate(prefix, teams, rounds)
    if not 0 <= len(prefix) <= stop <= teams * rounds or draws < 1:
        raise ValueError("Invalid roll-forward window")
    rng = np.random.default_rng(seed)
    owned = np.zeros((draws, teams, 6), dtype=int)
    history = np.zeros((draws, stop), dtype=int)
    rows = np.arange(draws)
    for i in range(stop):
        t = seat(i, teams)
        if i < len(prefix):
            p = prefix[i]
        else:
            recent = sum(
                (np.eye(6)[history[:, j]] for j in range(max(0, i - 4), i)), np.zeros((draws, 6))
            )
            probs = model.probabilities(phase(i, teams, rounds), owned[:, t], recent)
            p = (rng.random((draws, 1)) > probs.cumsum(axis=1)[:, :-1]).sum(axis=1)
        owned[rows, t, p] += 1
        history[:, i] = p
    return history[:, len(prefix) :], owned


def next_turn(model, teams, rounds, prefix, draws=512, seed=0):
    """Condition on the just-made pick. Never simulate the next pick itself."""
    validate(prefix, teams, rounds)
    if not 0 < len(prefix) <= teams * rounds:
        raise ValueError("Need a completed pick")
    t = seat(len(prefix) - 1, teams)
    stop = next((i for i in range(len(prefix), teams * rounds) if seat(i, teams) == t), None)
    if stop is None:
        return None
    future, _ = simulate(model, teams, rounds, prefix, stop, draws, seed)
    return np.stack([(future == p).sum(axis=1) for p in range(6)], axis=1)


def survival(counts, hazards):
    """Top remaining ranks survive if passed or move up when someone ahead goes."""
    h = np.asarray(hazards, dtype=float)
    if (h < 0).any() or not np.isfinite(h).all() or h.sum() > 1:
        raise ValueError("Invalid rank probabilities")
    ahead = h.cumsum() - h
    alive = [np.ones(len(h))]
    for _ in range(int(max(counts))):
        prev = alive[-1]
        alive.append((1 - h - ahead) * prev + ahead * np.roll(prev, 1))
    return np.array(alive)[counts].mean(axis=0)


def rank_rates(board, picks, names):
    """Shrink rank probabilities toward pooled counts with 20 prior picks."""
    return pooled_rates([(board, picks, names)])


def pooled_rates(rooms):
    counts = sum(rank_counts(*room) for room in rooms)
    pooled = (counts.sum(axis=0) + 1) / (counts.sum() + 4)
    return ((counts + 20 * pooled) / (counts.sum(axis=1, keepdims=True) + 20))[:, :3]


def rank_counts(board, picks, names):
    if len(picks) != len(names):
        raise ValueError("Missing identities")
    pool = [list(v) for v in board]
    counts = np.zeros((4, 4))
    for p, name in zip(picks, names):
        if p >= 4:
            continue
        idx = pool[p].index(name) if name in pool[p] else 3
        counts[p, min(idx, 3)] += 1
        if name in pool[p]:
            pool[p].remove(name)
    return counts


def availability(draws, remaining, hazards):
    """Probability still available, indexed by (position number, identity).

    remaining is ordered QB, RB, WR, TE. Remove the proposed pick first.
    Omit ranks beyond three and players missing from the independent board.
    """
    if draws is None:
        return None
    if len(remaining) != 4 or np.shape(hazards) != (4, 3):
        raise ValueError("Expected four skill positions and three rank probabilities")
    result = {}
    for pos, players in enumerate(remaining):
        chances = survival(draws[:, pos], hazards[pos])
        for name, prob in zip(players[:3], chances):
            result[pos, name] = float(prob)
    return result
