"""Hidden generator for t03. Lives in tests/, so the agent never sees it.

One dataset = one experiment: neurons recorded in several animals, one number per neuron
(change in log firing rate). Three levels: animal > session > neuron. Neurons of one animal
share an animal offset, neurons of one session share a session offset.
Two designs:
  between: each animal gets one condition
  within:  each animal gets both, and the effect is a difference inside the animal
Each animal has its own effect (random slope). In many experiments the animals with a big
effect also contribute many neurons, so a neuron-weighted average is biased.
Truth is the population effect: the mean over animals of (condition 1 minus condition 0).
"""
from __future__ import annotations

import numpy as np

CASES_PER_SEED = 150
MIX = (("between", 0.5), ("within", 0.5))


def _logu(rng, a, b):
    return float(np.exp(rng.uniform(np.log(a), np.log(b))))


def _noise(rng, sd, size):
    return sd * rng.standard_t(4, size=size) / np.sqrt(2.0)  # heavy tails, var = sd^2


def make_case(rng, design):
    tau = _logu(rng, 0.6, 2.0)       # sd between animals
    sd_e = _logu(rng, 0.7, 1.5)      # sd between neurons of one session
    kappa = tau * rng.uniform(0.0, 1.0)   # sd of the animal-specific effect
    rho = float(rng.choice([-1, 1]) * rng.uniform(0.4, 1.0)) if rng.random() < 0.6 else 0.0
    delta = 0.0 if rng.random() < 0.4 else float(rng.choice([-1, 1]) * rng.uniform(0.5, 2.0) * tau)
    animal, cond, val, sess = [], [], [], []
    sid = [0]

    def block(a_id, g, u, slope, w, n_base, sd_a):
        """Neurons of one animal under one condition, split over 1 to 3 sessions."""
        k = int(rng.integers(1, 4))
        n = max(3, int(round(n_base * np.exp(rng.normal(0, 0.3)))))
        sessions = np.array_split(np.arange(n), k)
        for part in sessions:
            if part.size == 0:
                continue
            off = rng.normal(0, 0.4 * sd_e)
            v = slope * g + u + w + off + _noise(rng, sd_a, part.size)
            animal.extend([a_id] * part.size); cond.extend([g] * part.size)
            val.extend(v); sess.extend([sid[0]] * part.size)
            sid[0] += 1

    def animal_params():
        u = rng.normal(0, tau)
        e = rng.normal()
        n_base = np.clip(np.exp(2.4 + rho * e + rng.normal(0, 0.6)), 3, 70)
        return u, delta + kappa * e, n_base, sd_e * float(np.exp(rng.normal(0, 0.4)))

    if design == "between":
        A = [int(rng.integers(3, 8)), int(rng.integers(3, 8))]
        a_id = 0
        for g in (0, 1):
            for _ in range(A[g]):
                u, slope, n_base, sd_a = animal_params()
                block(a_id, g, u, slope, 0.0, n_base, sd_a)
                a_id += 1
        n_animals = sum(A)
    else:
        n_animals = int(rng.integers(5, 10))
        omega = _logu(rng, 0.1, 0.5)  # animal-by-condition wobble
        for a_id in range(n_animals):
            u, slope, n_base, sd_a = animal_params()
            conds = (0, 1)
            if rng.random() < 0.15:   # this animal lost one condition
                conds = (int(rng.integers(0, 2)),)
            for g in conds:
                block(a_id, g, u, slope, rng.normal(0, omega), n_base, sd_a)
    perm = rng.permutation(len(val))  # rows arrive shuffled
    pick = lambda x, t: np.asarray(x, dtype=t)[perm]  # noqa: E731
    return (pick(animal, int), pick(cond, int), pick(val, float), pick(sess, int)), dict(
        design=design, delta=delta, tau=tau, n_animals=n_animals, null=bool(delta == 0.0), rho=rho)


def make_seed(seed, n=CASES_PER_SEED):
    rng = np.random.default_rng(seed)
    names = [k for k, _ in MIX]
    probs = [p for _, p in MIX]
    data, truth = [], []
    for d in rng.choice(names, size=n, p=probs):
        x, t = make_case(rng, str(d))
        data.append(x); truth.append(t)
    return data, truth


def pack(data):
    out = {"n_datasets": np.array(len(data))}
    for i, (a, c, v, s) in enumerate(data):
        out[f"animal_{i}"], out[f"cond_{i}"], out[f"value_{i}"], out[f"session_{i}"] = a, c, v, s
    return out
