"""Hidden generator for t05. Lives in tests/, so the agent never sees it.

One dataset = 24 neurons recorded for 1500 s (about 1 million spikes). All firing is Poisson
with a slow rate that depends on two shared smooth signals (0.3 to 1 s), so many pairs look
correlated on a coarse scale. Eight pairs also fire together on a fast scale: a fraction p of
the spikes of A cause an extra spike of B 1 to 4 ms later. Only those eight are true synchrony.
"""
from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d

CASES_PER_SEED = 3
N_NEURONS = 24
DUR_S = 1500.0
N_TRUE = 8
P_RANGE = (0.007, 0.02)


def _smooth(rng, n_grid, step, sigma_s):
    """A smooth random signal with unit variance (Gaussian-filtered noise), no sharp tip at lag 0."""
    z = gaussian_filter1d(rng.normal(size=n_grid), sigma_s / step, mode="wrap")
    return (z - z.mean()) / z.std()


def make_dataset(rng, dur=DUR_S, n_true=N_TRUE):
    dt = 0.001
    nb = int(dur / dt)
    step = 0.01
    grid = np.arange(0, dur + step, step)
    z = np.stack([np.interp(np.arange(nb) * dt, grid, _smooth(rng, grid.size, step, rng.uniform(0.3, 1.0))) for _ in range(2)])
    trains = []
    for _ in range(N_NEURONS):
        w = rng.normal(0, 0.6, 2)
        r0 = np.exp(rng.uniform(np.log(15), np.log(45)))
        rate = r0 * np.exp(w @ z - 0.5 * np.sum(w ** 2))
        cnt = rng.poisson(rate * dt)
        idx = np.repeat(np.arange(nb), cnt)
        trains.append(np.sort((idx + rng.random(idx.size)) * dt))
    pairs = set()
    while len(pairs) < n_true:
        a, b = sorted(rng.choice(N_NEURONS, 2, replace=False))
        pairs.add((int(a), int(b)))
    for a, b in sorted(pairs):
        p = rng.uniform(*P_RANGE)
        src = trains[a][rng.random(trains[a].size) < p]
        extra = src + rng.uniform(0.001, 0.004, src.size)
        trains[b] = np.sort(np.concatenate([trains[b], extra]))
    offsets = np.concatenate([[0], np.cumsum([t.size for t in trains])]).astype(np.int64)
    return dict(times=np.concatenate(trains), offsets=offsets, duration_s=np.array(dur)), sorted(pairs)


def make_seed(seed, n=CASES_PER_SEED):
    rng = np.random.default_rng(seed)
    data, truth = [], []
    for _ in range(n):
        d, p = make_dataset(rng)
        data.append(d); truth.append(p)
    return data, truth


def write_case(case, folder):
    from pathlib import Path
    d = Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    np.savez(d / "spikes.npz", **case)
