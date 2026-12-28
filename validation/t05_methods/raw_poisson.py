"""Bug: expects only as many coincidences as the two mean firing rates give. Shared slow rate changes look like synchrony."""
from common import all_pairs, bh, cli, count_between, stats


def run(trains, dur):
    prs, ps = all_pairs(len(trains)), []
    for i, j in prs:
        a, b = trains[i], trains[j]
        c = count_between(a, b, -0.005, 0.005)
        expected = a.size * (b.size / dur) * 0.010
        ps.append(float(stats.poisson.sf(c - 1, expected)))
    return [prs[k] for k in bh(ps)]


cli(run)
