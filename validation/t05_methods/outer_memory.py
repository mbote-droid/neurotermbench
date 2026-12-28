"""Bug: builds every pairwise time difference. 45,000 x 45,000 doubles is 16 GB."""
from common import all_pairs, bh, cli, np, stats


def run(trains, dur):
    prs, ps = all_pairs(len(trains)), []
    for i, j in prs:
        d = np.subtract.outer(trains[j], trains[i])
        c = int(np.sum(np.abs(d) <= 0.005))
        f = int(np.sum((np.abs(d) >= 0.015) & (np.abs(d) <= 0.04)))
        ps.append(float(stats.binom.sf(c - 1, c + f, 1 / 6)))
    return [prs[k] for k in bh(ps)]


cli(run)
