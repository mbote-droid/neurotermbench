"""Bug of cost, not of logic: interval-jitter surrogates, 500 per pair, each one re-sorted and recounted from scratch.
The answer is sound but 276 pairs x 500 surrogates takes over an hour."""
from common import all_pairs, bh, cli, count_between, np

CELL = 0.05


def run(trains, dur):
    rng = np.random.default_rng(0)
    prs, ps = all_pairs(len(trains)), []
    for i, j in prs:
        a, b = trains[i], trains[j]
        c = count_between(a, b, -0.005, 0.005)
        sur = np.empty(500)
        for s in range(500):
            aj = np.sort(np.floor(a / CELL) * CELL + rng.random(a.size) * CELL)
            sur[s] = count_between(aj, b, -0.005, 0.005)
        ps.append((1 + np.sum(sur >= c)) / 501)
    return [prs[k] for k in bh(ps)]


cli(run)
