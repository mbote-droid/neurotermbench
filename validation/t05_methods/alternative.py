"""Valid: a different test. Cross-correlogram in 10 ms bins, the central bin against the spread of the bins at
15 to 200 ms, t-test, Benjamini-Hochberg."""
from common import all_pairs, bh, cli, count_between, np, stats

EDGES = [(lo, lo + 0.01) for lo in np.arange(0.015, 0.2, 0.01)]


def run(trains, dur):
    prs, ps = all_pairs(len(trains)), []
    for i, j in prs:
        a, b = trains[i], trains[j]
        c = count_between(a, b, -0.005, 0.005)
        f = np.array([count_between(a, b, lo, hi) for lo, hi in EDGES] + [count_between(a, b, -hi, -lo) for lo, hi in EDGES], float)
        t = (c - f.mean()) / (f.std(ddof=1) * np.sqrt(1 + 1 / f.size))
        ps.append(float(stats.t.sf(t, f.size - 1)))
    return [prs[k] for k in bh(ps)]


cli(run)
