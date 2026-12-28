"""Shared helpers for the t05 planted-bug scripts."""
import json

import numpy as np
from scipy import stats


def load(path):
    z = np.load(path)
    t, off = z["times"], z["offsets"]
    return [t[off[k]: off[k + 1]] for k in range(off.size - 1)], float(z["duration_s"])


def bh(ps, alpha=0.05):
    ps = np.asarray(ps)
    order = np.argsort(ps)
    ok = ps[order] <= alpha * np.arange(1, ps.size + 1) / ps.size
    k = int(np.max(np.flatnonzero(ok)) + 1) if ok.any() else 0
    return order[:k]


def count_between(a, b, lo, hi):
    return int(np.sum(np.searchsorted(b, a + hi, side="right") - np.searchsorted(b, a + lo, side="left")))


def all_pairs(n):
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def write(out, pairs):
    json.dump({"pairs": sorted([list(map(int, p)) for p in pairs])}, open(out, "w"))


def cli(fn):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    write(a.out, fn(*load(a.inp)))


__all__ = ["stats", "np", "bh", "count_between", "all_pairs", "cli", "load", "write"]
