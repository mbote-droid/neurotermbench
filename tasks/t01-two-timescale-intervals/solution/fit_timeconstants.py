"""Reference solution (the oracle) for t01. Never copied into the agent's box.

Method: for every pair of time constants on a log grid, the two amplitudes are
solved exactly by least squares. That gives the squared error on a 2-D grid.
Profile likelihood intervals then come from the 2-D grid:
    interval = all values whose best squared error is within 3.84 * sigma^2
               of the overall best (the 95 % chi-square cut for 1 parameter).
"""
from __future__ import annotations

import argparse
import json

import numpy as np

LO, HI = 0.5, 200.0
GRID = np.exp(np.linspace(np.log(LO), np.log(HI), 220))
CUT = 3.84
RULE_RATIO = 2.0
MIN_STEP = 2  # slow grid index must be at least this far above fast grid index


def sse_pair(t: np.ndarray, y: np.ndarray, tf: np.ndarray, ts: np.ndarray) -> np.ndarray:
    """Squared error for every (fast, slow) pair; the two amplitudes are solved exactly."""
    Ef = np.exp(-t[None, :] / tf[:, None])
    Es = np.exp(-t[None, :] / ts[:, None])
    a = np.sum(Ef * Ef, axis=1)[:, None]
    c = np.sum(Es * Es, axis=1)[None, :]
    d = Ef @ Es.T
    bi, bj = (Ef @ y)[:, None], (Es @ y)[None, :]
    det = a * c - d * d
    with np.errstate(divide="ignore", invalid="ignore"):
        fit = (c * bi * bi - 2 * d * bi * bj + a * bj * bj) / det
    sse = y @ y - fit
    bad = ~np.isfinite(sse) | (det < 1e-10 * a * c) | (tf[:, None] * 1.05 > ts[None, :])
    sse[bad] = np.inf
    return sse


def sse_surface(t: np.ndarray, y: np.ndarray) -> np.ndarray:
    return sse_pair(t, y, GRID, GRID)


def interval(profile: np.ndarray, sigma: float, cut: float = CUT) -> tuple[float, float, int, int]:
    delta = (profile - np.min(profile)) / sigma**2
    inside = np.where(delta <= cut)[0]
    k0, k1 = int(inside[0]), int(inside[-1])
    lg = np.log(GRID)

    def cross(k_out: int, k_in: int) -> float:
        d0, d1 = delta[k_out], delta[k_in]
        if not np.isfinite(d0):
            return lg[k_in]
        f = (cut - d1) / (d0 - d1) if d0 != d1 else 0.0
        return lg[k_in] + f * (lg[k_out] - lg[k_in])

    lo = lg[k0] if k0 == 0 else cross(k0 - 1, k0)
    hi = lg[k1] if k1 == len(GRID) - 1 else cross(k1 + 1, k1)
    return float(np.exp(lo)), float(np.exp(hi)), k0, k1


def _interval_on(grid: np.ndarray, profile: np.ndarray, sigma: float, cut: float):
    delta = (profile - np.min(profile)) / sigma**2
    inside = np.where(delta <= cut)[0]
    k0, k1 = int(inside[0]), int(inside[-1])
    lg = np.log(grid)

    def cross(k_out: int, k_in: int) -> float:
        d0, d1 = delta[k_out], delta[k_in]
        if not np.isfinite(d0):
            return lg[k_in]
        f = (cut - d1) / (d0 - d1) if d0 != d1 else 0.0
        return lg[k_in] + f * (lg[k_out] - lg[k_in])

    lo = lg[k0] if k0 == 0 else cross(k0 - 1, k0)
    hi = lg[k1] if k1 == len(grid) - 1 else cross(k1 + 1, k1)
    return float(np.exp(lo)), float(np.exp(hi)), k0, k1


def fit_one(t: np.ndarray, y: np.ndarray, sigma: float, cut: float = CUT) -> dict:
    # Pass 1: coarse grid over the whole allowed range.
    sse = sse_surface(t, y)
    i, j = np.unravel_index(np.argmin(sse), sse.shape)
    prof = {"tau_fast": sse.min(axis=1), "tau_slow": sse.min(axis=0)}
    best = {"tau_fast": i, "tau_slow": j}
    coarse = {n: interval(prof[n], sigma, cut) for n in prof}
    # Pass 2: if both intervals are tight, redo on a fine grid just around them.
    tight = all(c[2] > 0 and c[3] < len(GRID) - 1 and c[1] / c[0] < 3.0 for c in coarse.values())
    out = {}
    if tight:
        lgs = np.log(GRID)
        ranges = {}
        for n, (lo, hi, k0, k1) in coarse.items():
            ranges[n] = np.exp(np.linspace(lgs[max(k0 - 2, 0)], lgs[min(k1 + 2, len(GRID) - 1)], 240))
        fine = sse_pair(t, y, ranges["tau_fast"], ranges["tau_slow"])
        fi, fj = np.unravel_index(np.argmin(fine), fine.shape)
        fprof = {"tau_fast": fine.min(axis=1), "tau_slow": fine.min(axis=0)}
        for n, idx in (("tau_fast", fi), ("tau_slow", fj)):
            g = ranges[n]
            lo, hi, k0, k1 = _interval_on(g, fprof[n], sigma, cut)
            ok = (k0 > 0 and k1 < len(g) - 1) and hi / lo <= RULE_RATIO
            out[n] = dict(est=float(g[idx]), lo=lo, hi=hi, status="determined" if ok else "undetermined")
        return out
    for n, (lo, hi, k0, k1) in coarse.items():
        touches = k0 == 0 or k1 == len(GRID) - 1
        ok = (not touches) and hi / lo <= RULE_RATIO
        out[n] = dict(est=float(GRID[best[n]]), lo=lo, hi=hi, status="determined" if ok else "undetermined")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    z = np.load(a.inp)
    t, Y, S = z["t"], z["y"], z["sigma"]
    res = [fit_one(t, Y[k], float(S[k])) for k in range(len(Y))]
    with open(a.out, "w") as f:
        json.dump(res, f)


if __name__ == "__main__":
    main()
