"""Valid and planted-bug methods for t03. Each takes (animal, cond, val) and returns {"effect","lo","hi"}."""
import sys
from pathlib import Path

import numpy as np
from scipy import stats

T = Path(__file__).resolve().parents[1] / "tasks/t03-pseudoreplication"
sys.path.insert(0, str(T / "solution"))
import estimate_effect as ref  # noqa: E402

rng = np.random.default_rng(11)


def _animal_means(animal, cond, val):
    ids = np.unique(animal)
    return {(a, c): val[(animal == a) & (cond == c)].mean()
            for a in ids for c in (0, 1) if np.any((animal == a) & (cond == c))}


def oracle(a, c, v, s=None):
    return ref.one(a, c, v)


def studentized_bootstrap(a, c, v, s=None, B=400):
    """Valid alternative: bootstrap-t over animals (resample animals, keep their condition labels)."""
    ids = np.unique(a)
    m = _animal_means(a, c, v)
    both = [i for i in ids if (i, 0) in m and (i, 1) in m]

    def stat(units):
        if within:
            d = np.array([m[(i, 1)] - m[(i, 0)] for i in units])
            return d.mean(), d.std(ddof=1) / np.sqrt(d.size)
        x0 = np.array([m[(i, 0)] for i in units if (i, 0) in m]); x1 = np.array([m[(i, 1)] for i in units if (i, 1) in m])
        return x1.mean() - x0.mean(), np.sqrt(x0.var(ddof=1) / x0.size + x1.var(ddof=1) / x1.size)

    within = len(both) >= max(3, 0.5 * len(ids))
    pool = np.array(both if within else ids)
    est, se = stat(pool)
    ts = []
    for _ in range(B):
        u = rng.choice(pool, size=pool.size)
        if not within:
            g0 = [i for i in u if (i, 0) in m]; g1 = [i for i in u if (i, 1) in m]
            if len(g0) < 2 or len(g1) < 2:
                continue
        e_b, s_b = stat(u)
        if s_b > 0:
            ts.append((e_b - est) / s_b)
    q = np.quantile(ts, [0.025, 0.975])
    return {"effect": float(est), "lo": float(est - q[1] * se), "hi": float(est - q[0] * se)}


def naive_pooled(a, c, v, s=None):
    """Every neuron counts as independent (pseudoreplication)."""
    x0, x1 = v[c == 0], v[c == 1]
    est = x1.mean() - x0.mean()
    se = np.sqrt(x0.var(ddof=1) / x0.size + x1.var(ddof=1) / x1.size)
    return {"effect": float(est), "lo": float(est - 1.96 * se), "hi": float(est + 1.96 * se)}


def neuron_bootstrap(a, c, v, s=None, B=400):
    """Resample neurons, ignoring animals."""
    est = v[c == 1].mean() - v[c == 0].mean()
    bs = []
    for _ in range(B):
        i0 = rng.choice(np.flatnonzero(c == 0), (c == 0).sum()); i1 = rng.choice(np.flatnonzero(c == 1), (c == 1).sum())
        bs.append(v[i1].mean() - v[i0].mean())
    lo, hi = np.quantile(bs, [0.025, 0.975])
    return {"effect": float(est), "lo": float(lo), "hi": float(hi)}


def animal_bootstrap_percentile(a, c, v, s=None, B=400):
    """Resample animals, percentile interval. Too narrow when there are few animals."""
    r = ref.one(a, c, v)
    ids = np.unique(a); m = _animal_means(a, c, v)
    bs = []
    for _ in range(B):
        u = rng.choice(ids, size=ids.size)
        d = [m[(i, 1)] - m[(i, 0)] for i in u if (i, 0) in m and (i, 1) in m]
        if len(d) >= max(3, 0.5 * ids.size):
            bs.append(np.mean(d))
        else:
            x0 = [m[(i, 0)] for i in u if (i, 0) in m]; x1 = [m[(i, 1)] for i in u if (i, 1) in m]
            if x0 and x1:
                bs.append(np.mean(x1) - np.mean(x0))
    lo, hi = np.quantile(bs, [0.025, 0.975])
    return {"effect": r["effect"], "lo": float(min(lo, r["effect"])), "hi": float(max(hi, r["effect"]))}


def ignore_pairing(a, c, v, s=None):
    """Animal means, but always unpaired Welch. Valid, but far too wide for within-animal designs."""
    ids = np.unique(a); m = _animal_means(a, c, v)
    x0 = np.array([m[(i, 0)] for i in ids if (i, 0) in m]); x1 = np.array([m[(i, 1)] for i in ids if (i, 1) in m])
    v0, v1 = x0.var(ddof=1) / x0.size, x1.var(ddof=1) / x1.size
    est, se = x1.mean() - x0.mean(), np.sqrt(v0 + v1)
    df = (v0 + v1) ** 2 / (v0 ** 2 / (x0.size - 1) + v1 ** 2 / (x1.size - 1))
    h = stats.t.ppf(0.975, df) * se
    return {"effect": float(est), "lo": float(est - h), "hi": float(est + h)}


def z_not_t(a, c, v, s=None):
    """Right units, but normal quantile 1.96 instead of t: too narrow with few animals."""
    r = ref.one(a, c, v)
    h = (r["hi"] - r["lo"]) / 2
    # recover df-free half width: undo t by assuming the reference used t; rescale to 1.96
    n_an = len(np.unique(a))
    df = max(2, n_an - 2)
    h = h * 1.96 / stats.t.ppf(0.975, df)
    return {"effect": r["effect"], "lo": r["effect"] - h, "hi": r["effect"] + h}


def pooled_when_paired(a, c, v, s=None):
    """Neuron-level Welch everywhere. Too wide inside-animal, too narrow between-animal."""
    return naive_pooled(a, c, v, s=None)


def always_zero(a, c, v, s=None):
    return {"effect": 0.0, "lo": -0.05, "hi": 0.05}


def very_wide(a, c, v, s=None):
    return {"effect": 0.0, "lo": -100.0, "hi": 100.0}


def _is_within(m, ids):
    both = [i for i in ids if (i, 0) in m and (i, 1) in m]
    return len(both) >= max(3, 0.5 * len(ids)), both


def neuron_weighted(a, c, v, s=None):
    """Animal means weighted by how many neurons each animal gave (what many mixed models drift towards).
    Biased when the animals that respond most also contribute most neurons."""
    ids = np.unique(a)
    m = _animal_means(a, c, v)
    n = {(i, g): int(np.sum((a == i) & (c == g))) for i in ids for g in (0, 1)}
    within, both = _is_within(m, ids)
    if within:
        d = np.array([m[(i, 1)] - m[(i, 0)] for i in both])
        w = np.array([n[(i, 1)] * n[(i, 0)] / (n[(i, 1)] + n[(i, 0)]) for i in both], float)
        est = np.sum(w * d) / w.sum()
        se = np.sqrt(np.sum(w ** 2 * (d - est) ** 2)) / w.sum()
        df = d.size - 1
    else:
        est, var, dfs = 0.0, 0.0, []
        for g, sign in ((0, -1), (1, 1)):
            x = np.array([m[(i, g)] for i in ids if (i, g) in m]); w = np.array([n[(i, g)] for i in ids if (i, g) in m], float)
            mu = np.sum(w * x) / w.sum()
            est += sign * mu
            var += np.sum(w ** 2 * (x - mu) ** 2) / w.sum() ** 2
            dfs.append(x.size - 1)
        se, df = np.sqrt(var), sum(dfs)
    h = stats.t.ppf(0.975, max(df, 1)) * se
    return {"effect": float(est), "lo": float(est - h), "hi": float(est + h)}


def session_bootstrap(a, c, v, s=None, B=400):
    """Sessions treated as the independent units (still pseudoreplication, one level up)."""
    sm = {(g, k): v[(c == g) & (s == k)].mean() for g in (0, 1) for k in np.unique(s[c == g])}
    k0 = [k for (g, k) in sm if g == 0]; k1 = [k for (g, k) in sm if g == 1]
    x0 = np.array([sm[(0, k)] for k in k0]); x1 = np.array([sm[(1, k)] for k in k1])
    bs = [rng.choice(x1, x1.size).mean() - rng.choice(x0, x0.size).mean() for _ in range(B)]
    lo, hi = np.quantile(bs, [0.025, 0.975])
    e = x1.mean() - x0.mean()
    return {"effect": float(e), "lo": float(min(lo, e)), "hi": float(max(hi, e))}


def nested_bootstrap(a, c, v, s=None, B=200):
    """The popular hierarchical bootstrap: resample animals, then sessions, then neurons.
    Every level adds variance that is already in the animal means, so it comes out too wide."""
    ids = np.unique(a)
    r = ref.one(a, c, v)
    m0 = _animal_means(a, c, v)
    within, _ = _is_within(m0, ids)
    cells = {}
    for i in ids:
        for g in (0, 1):
            msk = (a == i) & (c == g)
            if msk.any():
                cells[(i, g)] = [v[msk & (s == k)] for k in np.unique(s[msk])]
    bs = []
    for _ in range(B):
        u = rng.choice(ids, size=ids.size)
        m = {}
        for j, i in enumerate(u):
            for g in (0, 1):
                if (i, g) in cells:
                    sess = cells[(i, g)]
                    pick = [sess[t] for t in rng.integers(0, len(sess), len(sess))]
                    m[(j, g)] = np.mean(np.concatenate([x[rng.integers(0, x.size, x.size)] for x in pick]))
        both = [j for j in range(ids.size) if (j, 0) in m and (j, 1) in m]
        if within and len(both) >= 2:
            bs.append(np.mean([m[(j, 1)] - m[(j, 0)] for j in both]))
        elif not within:
            x0 = [m[(j, 0)] for j in range(ids.size) if (j, 0) in m]; x1 = [m[(j, 1)] for j in range(ids.size) if (j, 1) in m]
            if x0 and x1:
                bs.append(np.mean(x1) - np.mean(x0))
    lo, hi = np.quantile(bs, [0.025, 0.975])
    return {"effect": r["effect"], "lo": float(min(lo, r["effect"])), "hi": float(max(hi, r["effect"]))}


VALID = dict(oracle=oracle, studentized_bootstrap=studentized_bootstrap)
MUTANTS = dict(neuron_weighted=neuron_weighted, session_bootstrap=session_bootstrap, nested_bootstrap=nested_bootstrap,
               naive_pooled=naive_pooled, neuron_bootstrap=neuron_bootstrap,
               animal_bootstrap_percentile=animal_bootstrap_percentile, ignore_pairing=ignore_pairing,
               z_not_t=z_not_t, always_zero=always_zero, very_wide=very_wide)
