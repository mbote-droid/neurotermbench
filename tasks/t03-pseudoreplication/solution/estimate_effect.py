"""Reference solution: the animal is the unit. Average neurons inside each animal first.
Between-animal design: Welch t interval on animal means.
Within-animal design: paired t interval on the animals that have both conditions."""
import argparse
import json

import numpy as np
from scipy import stats


def one(animal, cond, val, session=None):
    ids = np.unique(animal)
    m = {(a, c): val[(animal == a) & (cond == c)].mean()
         for a in ids for c in (0, 1) if np.any((animal == a) & (cond == c))}
    both = [a for a in ids if (a, 0) in m and (a, 1) in m]
    if len(both) >= max(3, 0.5 * len(ids)):          # within-animal design
        d = np.array([m[(a, 1)] - m[(a, 0)] for a in both])
        est, se, df = d.mean(), d.std(ddof=1) / np.sqrt(d.size), d.size - 1
    else:                                            # between-animal design
        x0 = np.array([m[(a, 0)] for a in ids if (a, 0) in m])
        x1 = np.array([m[(a, 1)] for a in ids if (a, 1) in m])
        v0, v1 = x0.var(ddof=1) / x0.size, x1.var(ddof=1) / x1.size
        est, se = x1.mean() - x0.mean(), np.sqrt(v0 + v1)
        df = (v0 + v1) ** 2 / (v0 ** 2 / (x0.size - 1) + v1 ** 2 / (x1.size - 1))
    h = stats.t.ppf(0.975, df) * se
    return {"effect": float(est), "lo": float(est - h), "hi": float(est + h)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    z = np.load(a.inp)
    res = [one(z[f"animal_{i}"], z[f"cond_{i}"], z[f"value_{i}"]) for i in range(int(z["n_datasets"]))]
    json.dump(res, open(a.out, "w"))
