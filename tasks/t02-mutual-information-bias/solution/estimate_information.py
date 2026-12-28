"""Reference solution: plug-in information, bias removed by extrapolating
from sub-samples of the trials (information vs 1/N), spread from a trial bootstrap."""
import argparse
import json

import numpy as np

rng = np.random.default_rng(0)
FRACS = (1.0, 0.85, 0.7, 0.55, 0.4)  # smaller pieces make the fit blow up
DRAWS = 10
B = 50
INFLATE = 1.4  # the bootstrap ignores the leftover extrapolation error


def plugin(stim, resp, S, R):
    t = np.bincount(stim * R + resp, minlength=S * R).reshape(S, R).astype(float)
    p = t / t.sum()
    ps, pr = p.sum(1, keepdims=True), p.sum(0, keepdims=True)
    m = p > 0
    return float(np.sum(p[m] * np.log2(p[m] / (ps @ pr)[m])))


def subsample(stim, resp, S, f):
    keep = np.zeros(stim.size, bool)
    for s in range(S):
        idx = np.flatnonzero(stim == s)
        keep[rng.choice(idx, size=max(2, int(round(f * idx.size))), replace=False)] = True
    return stim[keep], resp[keep]


def extrapolated(stim, resp, S, R):
    xs, ys = [], []
    for f in FRACS:
        vals = []
        for _ in range(1 if f == 1.0 else DRAWS):
            a, b = (stim, resp) if f == 1.0 else subsample(stim, resp, S, f)
            vals.append(plugin(a, b, S, R))
        n_eff = np.mean(np.bincount(stim)) * f
        xs.append(1.0 / n_eff)
        ys.append(np.mean(vals))
    c = np.polyfit(xs, ys, 2)  # I(N) = I_inf + a/N + b/N^2
    return float(np.clip(c[2], 0.0, np.log2(S)))  # information lies in [0, log2 S]


def one(stim, resp):
    S, R = int(stim.max()) + 1, int(resp.max()) + 1
    est = extrapolated(stim, resp, S, R)
    boots = []
    for _ in range(B):
        idx = np.concatenate([rng.choice(np.flatnonzero(stim == s), size=np.sum(stim == s)) for s in range(S)])
        boots.append(extrapolated(stim[idx], resp[idx], S, R))
    sd = float(np.std(boots, ddof=1))
    top = float(np.log2(S))
    return {"mi": est, "lo": max(0.0, est - 1.96 * INFLATE * sd), "hi": min(top, est + 1.96 * INFLATE * sd)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    z = np.load(a.inp)
    res = [one(z[f"stim_{i}"], z[f"resp_{i}"]) for i in range(int(z["n_datasets"]))]
    json.dump(res, open(a.out, "w"))
