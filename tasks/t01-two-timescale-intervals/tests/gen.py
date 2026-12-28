"""Hidden case generator for t01. It lives in tests/, so the agent never sees it.

Each case is a voltage trace after a current step ends:
    y(t) = A_fast * exp(-t / tau_fast) + A_slow * exp(-t / tau_slow) + noise
The noise SD is known to the agent. Truth is only ever used by the grader.
"""
from __future__ import annotations

import numpy as np

LO, HI = 0.5, 200.0  # allowed range for both time constants, ms
DT, T_END = 0.5, 100.0  # sample spacing and window, ms
T = np.arange(0.0, T_END, DT)
CASES_PER_SEED = 240
MIX = (("separable", 0.35), ("moderate", 0.40), ("confounded", 0.25))


def _logu(rng: np.random.Generator, a: float, b: float) -> float:
    return float(np.exp(rng.uniform(np.log(a), np.log(b))))


def make_case(rng: np.random.Generator, klass: str) -> dict:
    unid: list[str] = []
    if klass == "separable":
        tf = _logu(rng, 1.5, 6.0)
        ts = tf * _logu(rng, 5.0, 12.0)
        af, as_ = rng.uniform(2.0, 6.0), rng.uniform(2.0, 6.0)
        sigma = _logu(rng, 0.04, 0.10)
    elif klass == "moderate":
        tf = _logu(rng, 1.5, 8.0)
        ts = tf * _logu(rng, 1.8, 4.0)
        af, as_ = rng.uniform(1.5, 5.0), rng.uniform(1.5, 5.0)
        sigma = _logu(rng, 0.03, 0.12)
    elif klass == "confounded":
        if rng.random() < 0.5:  # the two time constants nearly merge
            tf = _logu(rng, 2.0, 15.0)
            ts = tf * rng.uniform(1.03, 1.25)
            af, as_ = rng.uniform(2.0, 5.0), rng.uniform(2.0, 5.0)
            sigma = _logu(rng, 0.05, 0.15)
            unid = ["tau_fast", "tau_slow"]
        else:  # the fast part is buried in the noise
            tf = _logu(rng, 1.5, 6.0)
            ts = tf * _logu(rng, 4.0, 12.0)
            af, as_ = rng.uniform(0.05, 0.2), rng.uniform(2.0, 6.0)
            sigma = _logu(rng, 0.08, 0.15)
            unid = ["tau_fast"]
    else:
        raise ValueError(klass)
    return dict(klass=klass, tau_fast=tf, tau_slow=ts, a_fast=af, a_slow=as_, sigma=sigma, unidentifiable=unid)


def make_seed(seed: int, n: int = CASES_PER_SEED) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """Return (y, sigma, truth) for one seed. Fully determined by the seed."""
    rng = np.random.default_rng(seed)
    names = [k for k, _ in MIX]
    probs = [p for _, p in MIX]
    klasses = rng.choice(names, size=n, p=probs)
    truth, ys, sig = [], [], []
    for k in klasses:
        c = make_case(rng, str(k))
        y = c["a_fast"] * np.exp(-T / c["tau_fast"]) + c["a_slow"] * np.exp(-T / c["tau_slow"])
        y = y + rng.normal(0.0, c["sigma"], size=T.size)
        truth.append(c)
        ys.append(y)
        sig.append(c["sigma"])
    return np.array(ys), np.array(sig), truth
