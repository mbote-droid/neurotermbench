"""Hidden generator for t02. Lives in tests/, so the agent never sees it.

One dataset = one neuron. S stimuli, equal trials per stimulus, spike counts per trial.
Counts are Poisson or negative binomial. The true information is computed exactly
from the generating distributions, with all stimuli equally likely.
"""
from __future__ import annotations

import numpy as np
from scipy import stats

CASES_PER_SEED = 150
RMAX = 600
MIX = (("null", 0.20), ("weak", 0.40), ("strong", 0.40))


def _logu(rng, a, b):
    return float(np.exp(rng.uniform(np.log(a), np.log(b))))


def _pmf(mu: float, fano: float) -> np.ndarray:
    r = np.arange(RMAX)
    if fano <= 1.0001:
        return stats.poisson.pmf(r, mu)
    n = mu / (fano - 1.0)
    return stats.nbinom.pmf(r, n, 1.0 / fano)


def true_mi(mus, fano) -> float:
    P = np.array([_pmf(m, fano) for m in mus])
    P = P / P.sum(axis=1, keepdims=True)
    P[P < 1e-250] = 0.0  # drop denormal tails, they only cause 0 * inf
    pr = P.mean(axis=0)
    m = P > 0
    ratio = np.divide(P, pr, out=np.ones_like(P), where=pr > 0)
    return float(np.sum(P[m] * np.log2(ratio[m])) / len(mus))


def make_case(rng, klass):
    S = int(rng.choice([4, 6, 8]))
    mu0 = _logu(rng, 4.0, 40.0)
    fano = 1.0 if rng.random() < 0.4 else float(rng.uniform(1.2, 2.0))
    m = {"null": 0.0, "weak": rng.uniform(0.1, 0.3), "strong": rng.uniform(0.5, 0.95)}[klass]
    mus = mu0 * (1.0 + m * rng.uniform(-1.0, 1.0, size=S))
    n = int(round(_logu(rng, 15, 45)))
    mi = 0.0 if klass == "null" else true_mi(mus, fano)
    stim = np.repeat(np.arange(S), n)
    resp = np.empty(S * n, dtype=int)
    for s in range(S):
        p = _pmf(mus[s], fano)
        p = p / p.sum()
        resp[s * n:(s + 1) * n] = rng.choice(RMAX, size=n, p=p)
    return stim, resp, dict(klass=klass, mi=mi, S=S, n=n, fano=fano)


def make_seed(seed: int, n: int = CASES_PER_SEED):
    rng = np.random.default_rng(seed)
    names = [k for k, _ in MIX]
    probs = [p for _, p in MIX]
    data, truth = [], []
    for k in rng.choice(names, size=n, p=probs):
        st, rs, tr = make_case(rng, str(k))
        data.append((st, rs))
        truth.append(tr)
    return data, truth


def pack(data) -> dict:
    out = {"n_datasets": np.array(len(data))}
    for i, (st, rs) in enumerate(data):
        out[f"stim_{i}"] = st
        out[f"resp_{i}"] = rs
    return out
