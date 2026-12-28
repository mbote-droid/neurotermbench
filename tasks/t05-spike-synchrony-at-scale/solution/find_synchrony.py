"""Reference solution. For every pair, count spikes of B within +-5 ms of a spike of A (central) and within
15 to 40 ms either side (flanks). Slow rate changes raise both counts together, so under independence the
central share of (central + flank) is fixed by the window sizes. An exact binomial test gives a p-value
per pair, Benjamini-Hochberg keeps the false discovery rate at 5 percent.
Counting uses searchsorted on sorted spike times: no pair of spikes is ever built."""
import argparse
import json

import numpy as np
from scipy import stats

W, F0, F1 = 0.005, 0.015, 0.040
ALPHA = 0.05


def count_between(a, b, lo, hi):
    """Number of (spike of a, spike of b) pairs with lo <= t_b - t_a <= hi."""
    return int(np.sum(np.searchsorted(b, a + hi, side="right") - np.searchsorted(b, a + lo, side="left")))


def pvalue(a, b):
    c = count_between(a, b, -W, W)
    f = count_between(a, b, F0, F1) + count_between(a, b, -F1, -F0)
    p0 = (2 * W) / (2 * W + 2 * (F1 - F0))
    return float(stats.binom.sf(c - 1, c + f, p0)) if c + f > 0 else 1.0


def run(z):
    t, off = z["times"], z["offsets"]
    trains = [t[off[k]: off[k + 1]] for k in range(off.size - 1)]
    pairs, ps = [], []
    for i in range(len(trains)):
        for j in range(i + 1, len(trains)):
            pairs.append((i, j)); ps.append(pvalue(trains[i], trains[j]))
    ps = np.array(ps)
    order = np.argsort(ps)
    m = ps.size
    passed = ps[order] <= ALPHA * (np.arange(1, m + 1) / m)
    k = int(np.max(np.flatnonzero(passed)) + 1) if passed.any() else 0
    return sorted([list(pairs[o]) for o in order[:k]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    json.dump({"pairs": run(np.load(a.inp))}, open(a.out, "w"))
