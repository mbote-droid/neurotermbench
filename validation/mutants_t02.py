"""Valid and planted-bug methods for t02. Each takes (stim, resp) and returns {"mi","lo","hi"}."""
import sys
from pathlib import Path

import numpy as np

T = Path(__file__).resolve().parents[1] / "tasks/t02-mutual-information-bias"
sys.path.insert(0, str(T / "solution"))
import estimate_information as ref  # noqa: E402

rng = np.random.default_rng(5)


def _dims(st, rs):
    return int(st.max()) + 1, int(rs.max()) + 1


def _boot_sd(st, rs, fn, B=60):
    S = int(st.max()) + 1
    v = []
    for _ in range(B):
        idx = np.concatenate([rng.choice(np.flatnonzero(st == s), size=np.sum(st == s)) for s in range(S)])
        v.append(fn(st[idx], rs[idx]))
    return float(np.std(v, ddof=1))


def _pack(est, sd, S):
    est = float(np.clip(est, 0.0, np.log2(S)))
    return {"mi": est, "lo": max(0.0, est - 1.96 * sd), "hi": min(np.log2(S), est + 1.96 * sd)}


def oracle(st, rs):
    return ref.one(st, rs)


def jackknife(st, rs):
    """Valid alternative: delete-one-trial jackknife bias correction, bootstrap spread."""
    S, R = _dims(st, rs)
    n = st.size
    full = ref.plugin(st, rs, S, R)
    loo = np.array([ref.plugin(np.delete(st, i), np.delete(rs, i), S, R) for i in range(n)])
    est = n * full - (n - 1) * loo.mean()
    sd = _boot_sd(st, rs, lambda a, b: n * ref.plugin(a, b, S, R) - (n - 1) * np.mean(
        [ref.plugin(np.delete(a, j), np.delete(b, j), S, R) for j in rng.choice(n, 12, replace=False)]), B=40)
    return _pack(est, sd, S)


def plugin(st, rs):
    S, R = _dims(st, rs)
    return _pack(ref.plugin(st, rs, S, R), _boot_sd(st, rs, lambda a, b: ref.plugin(a, b, S, R)), S)


def miller_madow(st, rs):
    S, R = _dims(st, rs)
    seen = len(np.unique(rs))
    corr = (seen - 1) * (S - 1) / (2 * st.size * np.log(2))
    return _pack(ref.plugin(st, rs, S, R) - corr, _boot_sd(st, rs, lambda a, b: ref.plugin(a, b, S, R)), S)


def shuffle_subtract(st, rs):
    S, R = _dims(st, rs)
    sh = np.mean([ref.plugin(rng.permutation(st), rs, S, R) for _ in range(20)])
    return _pack(ref.plugin(st, rs, S, R) - sh, _boot_sd(st, rs, lambda a, b: ref.plugin(a, b, S, R)), S)


def overconfident(st, rs):
    r = ref.one(st, rs)
    return {"mi": r["mi"], "lo": max(0.0, r["mi"] - 0.01), "hi": r["mi"] + 0.01}


def zero(st, rs):
    return {"mi": 0.0, "lo": 0.0, "hi": 0.05}


def always_wide(st, rs):
    S = int(st.max()) + 1
    top = float(np.log2(S))
    return {"mi": top / 2, "lo": 0.0, "hi": top}


def impossible(st, rs):
    r = ref.one(st, rs)
    return {"mi": r["mi"] + 9.0, "lo": r["lo"] + 9.0, "hi": r["hi"] + 9.0}


def _extrap2(st, rs, S, R):
    xs, ys = [], []
    for f in (1.0, 0.7, 0.5):
        v = [ref.plugin(*((st, rs) if f == 1 else ref.subsample(st, rs, S, f)), S, R) for _ in range(1 if f == 1 else 10)]
        xs.append(1 / (np.mean(np.bincount(st)) * f)); ys.append(np.mean(v))
    return float(np.clip(np.polyfit(xs, ys, 2)[2], 0, np.log2(S)))


def other_extrapolation(st, rs):
    """Valid alternative: same idea (information vs 1/N), fewer pieces, its own bootstrap."""
    S, R = _dims(st, rs)
    est = _extrap2(st, rs, S, R)
    sd = _boot_sd(st, rs, lambda a, b: _extrap2(a, b, S, R), B=40) * 1.4
    return _pack(est, sd, S)


VALID = dict(oracle=oracle, other_extrapolation=other_extrapolation)
MUTANTS = dict(jackknife=jackknife, plugin=plugin, miller_madow=miller_madow, shuffle_subtract=shuffle_subtract,
               overconfident=overconfident, zero=zero, always_wide=always_wide, impossible=impossible)
