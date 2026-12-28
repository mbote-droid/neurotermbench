"""Wrong answers planted on purpose, plus one different-but-valid method.

Every mutant must score 0. The 'bayes' method is a legitimate alternative and
must score 1, so the grader does not only accept one way of working.
Each function takes (t, y, sigma) for one recording and returns the result dict.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.optimize import curve_fit

SOL = Path(__file__).resolve().parents[1] / "tasks/t01-two-timescale-intervals/solution"
sys.path.insert(0, str(SOL))
import fit_timeconstants as ref  # noqa: E402

LO, HI = ref.LO, ref.HI


def _status(lo, hi):
    return "determined" if (lo > LO * 1.001 and hi < HI / 1.001 and hi / lo <= 2.0) else "undetermined"


def oracle(t, y, sigma):
    return ref.fit_one(t, y, sigma)


def empty(t, y, sigma):
    e = dict(est=1.0, lo=0.5, hi=200.0, status="undetermined")
    return dict(tau_fast=dict(e), tau_slow=dict(e))


def always_undetermined(t, y, sigma):
    r = ref.fit_one(t, y, sigma)
    for p in r.values():
        p["status"] = "undetermined"
    return r


def overconfident(t, y, sigma):
    r = ref.fit_one(t, y, sigma)
    for p in r.values():
        est = min(max(p["est"], LO * 1.2), HI / 1.2)
        p["est"], p["lo"], p["hi"], p["status"] = est, est * 0.95, est * 1.05, "determined"
    return r


def wrong_cutoff(t, y, sigma):  # 68 % cut instead of 95 %
    return ref_cut(t, y, sigma, 1.0)


def ref_cut(t, y, sigma, cut):
    return ref.fit_one(t, y, sigma, cut=cut)


def swapped(t, y, sigma):
    r = ref.fit_one(t, y, sigma)
    return dict(tau_fast=r["tau_slow"], tau_slow=r["tau_fast"])


def _two_exp(t, a1, t1, a2, t2):
    return a1 * np.exp(-t / t1) + a2 * np.exp(-t / t2)


def wald(t, y, sigma):
    """The usual shortcut: best fit, then +/- 1.96 standard errors from the optimizer."""
    best = None
    for t1 in (2.0, 5.0):
        for t2 in (20.0, 50.0):
            try:
                p, cov = curve_fit(_two_exp, t, y, p0=[2, t1, 2, t2], sigma=np.full_like(t, sigma),
                                   absolute_sigma=True, bounds=([-50, LO, -50, LO], [50, HI, 50, HI]),
                                   maxfev=4000)
            except Exception:  # noqa: BLE001
                continue
            r = float(np.sum((y - _two_exp(t, *p)) ** 2))
            if best is None or r < best[0]:
                best = (r, p, cov)
    if best is None:
        return empty(t, y, sigma)
    _, p, cov = best
    pairs = sorted([(p[1], np.sqrt(abs(cov[1, 1]))), (p[3], np.sqrt(abs(cov[3, 3])))])
    out = {}
    for name, (tau, se) in zip(("tau_fast", "tau_slow"), pairs):
        lo, hi = max(tau - 1.96 * se, 1e-3), tau + 1.96 * se
        lo = min(lo, tau)
        out[name] = dict(est=float(tau), lo=float(lo), hi=float(hi), status=_status(lo, hi))
    return out


def single_exponential(t, y, sigma):
    p, cov = curve_fit(lambda t, a, tau: a * np.exp(-t / tau), t, y, p0=[4, 20], bounds=([-50, LO], [50, HI]))
    tau, se = p[1], float(np.sqrt(abs(cov[1, 1])))
    e = dict(est=float(tau), lo=float(tau - 1.96 * se), hi=float(tau + 1.96 * se), status="determined")
    e["lo"] = max(e["lo"], 0.6 * tau)
    e["hi"] = min(e["hi"], 1.3 * tau)
    return dict(tau_fast=dict(e), tau_slow=dict(e))


def _post(t, y, sigma, tf, ts):
    sse = ref.sse_pair(t, y, tf, ts)
    Ef, Es = np.exp(-t[None, :] / tf[:, None]), np.exp(-t[None, :] / ts[:, None])
    a, c, d = np.sum(Ef * Ef, axis=1)[:, None], np.sum(Es * Es, axis=1)[None, :], Ef @ Es.T
    with np.errstate(divide="ignore", invalid="ignore"):
        lp = -(sse - np.min(sse[np.isfinite(sse)])) / (2 * sigma**2) - 0.5 * np.log(a * c - d * d)
    lp[~np.isfinite(sse)] = -np.inf
    w = np.exp(lp - np.max(lp[np.isfinite(lp)]))
    w[~np.isfinite(w)] = 0
    return w / w.sum()


def bayes(t, y, sigma):
    """A different legitimate method: flat prior on ln(tau), marginal posterior, central 95 % interval."""
    G = ref.GRID
    w = _post(t, y, sigma, G, G)
    lg = np.log(G)
    names = ("tau_fast", "tau_slow")
    margs = (w.sum(axis=1), w.sum(axis=0))
    # tighten the grid around the posterior mass when it is narrow
    grids = [G, G]
    if all(np.interp(0.9995, np.cumsum(m), lg) - np.interp(0.0005, np.cumsum(m), lg) < np.log(3) for m in margs):
        grids = []
        for m in margs:
            c = np.cumsum(m)
            grids.append(np.exp(np.linspace(np.interp(0.0005, c, lg) - 0.08, np.interp(0.9995, c, lg) + 0.08, 300)))
        w = _post(t, y, sigma, grids[0], grids[1])
        margs = (w.sum(axis=1), w.sum(axis=0))
    bi, bj = np.unravel_index(np.argmax(w), w.shape)
    out = {}
    for name, m, g, bk in zip(names, margs, grids, (bi, bj)):
        cdf = np.cumsum(m)
        lgg = np.log(g)
        lo = float(np.exp(np.interp(0.025, cdf, lgg)))
        hi = float(np.exp(np.interp(0.975, cdf, lgg)))
        est = float(g[int(bk)])
        lo, hi = min(lo, est), max(hi, est)
        out[name] = dict(est=est, lo=lo, hi=hi, status=_status(lo, hi))
    return out


MUTANTS = dict(empty=empty, always_undetermined=always_undetermined, overconfident=overconfident,
               wrong_cutoff=wrong_cutoff, swapped=swapped, wald=wald, single_exponential=single_exponential)
VALID = dict(oracle=oracle, bayes=bayes)
