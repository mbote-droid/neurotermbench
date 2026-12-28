"""One configurable membrane solver. Each method script turns some options on or off.
Options that are not a bug: the solver, its tolerance, the step. Options that are a bug: singular, q10,
units, init, detect, edges."""
import argparse
import json

import numpy as np
from scipy.integrate import solve_ivp

T_REF = 6.3


def vt(x, y, safe):
    z = x / y
    if safe:
        return y if abs(z) < 1e-9 else x / -np.expm1(-z)
    return x / (1.0 - np.exp(-z))  # 0/0 at the singular point


def build(p, dens_of, q10="rates", safe=True, units="ok"):
    phi = 3.0 ** ((p["temperature_C"] - T_REF) / 10.0) if q10 != "none" else 1.0
    pg = phi if q10 == "all" else 1.0
    area = p["area_um2"] * 1e-8
    unit = {"ok": 1e-3, "no_micro": 1.0, "per_um2": 1e-3 / 1e-8 * 1e-8}[units] if units != "per_um2" else 1e-3
    if units == "per_um2":
        area = p["area_um2"]  # forgot the um2 -> cm2 factor

    def gates(v):
        am = phi * 0.1 * vt(v + 40.0, 10.0, safe); bm = phi * 4.0 * np.exp(-(v + 65.0) / 18.0)
        ah = phi * 0.07 * np.exp(-(v + 65.0) / 20.0); bh = phi / (1.0 + np.exp(-(v + 35.0) / 10.0))
        an = phi * 0.01 * vt(v + 55.0, 10.0, safe); bn = phi * 0.125 * np.exp(-(v + 65.0) / 80.0)
        return am, bm, ah, bh, an, bn

    def rhs(t, y):
        v, m, h, n = y
        am, bm, ah, bh, an, bn = gates(v)
        i = pg * (p["gNa_mS_cm2"] * m ** 3 * h * (v - p["ENa_mV"]) + p["gK_mS_cm2"] * n ** 4 * (v - p["EK_mV"])
                  + p["gL_mS_cm2"] * (v - p["EL_mV"]))
        return np.array([(dens_of(t) - i) / p["C_uF_cm2"], am * (1 - m) - bm * m, ah * (1 - h) - bh * h, an * (1 - n) - bn * n])
    return rhs, gates, unit, area


def start(p, gates, init):
    v0 = p["v0_mV"]
    am, bm, ah, bh, an, bn = gates(v0)
    if init == "zero":
        return np.array([v0, 0.0, 0.0, 0.0])
    if init == "half":
        return np.array([v0, 0.5, 0.5, 0.5])
    return np.array([v0, am / (am + bm), ah / (ah + bh), an / (an + bn)])


def segments(p):
    s = p["protocol"] + [{"t_ms": p["duration_ms"], "I_nA": 0.0}]
    return [(s[k]["t_ms"], s[k + 1]["t_ms"], s[k]["I_nA"]) for k in range(len(s) - 1) if s[k + 1]["t_ms"] > s[k]["t_ms"]]


def run(p, solver="LSODA", rtol=1e-9, atol=1e-11, edges=True, detect="events", grid=0.1, q10="rates",
        safe=True, units="ok", init="steady", fixed_dt=None, order=4):
    segs = segments(p)
    cur = {"i": 0.0}
    area_cache = {}

    def dens_global(t):
        for a, b, i in segs:
            if a <= t < b:
                return i * area_cache["k"]
        return 0.0
    rhs, gates, unit, area = build(p, lambda t: cur["i"] if edges else dens_global(t), q10, safe, units)
    kfac = unit / area
    area_cache["k"] = kfac
    y = start(p, gates, init)
    spikes, vmax, vmin = [], y[0], y[0]
    pieces = segs if edges else [(0.0, p["duration_ms"], 0.0)]
    for a, b, i in pieces:
        cur["i"] = i * kfac
        if fixed_dt:
            n = max(1, int(np.ceil((b - a) / fixed_dt))); h = (b - a) / n
            t = a
            for _ in range(n):
                if order == 1:
                    yn = y + h * rhs(t, y)
                else:
                    k1 = rhs(t, y); k2 = rhs(t + h / 2, y + h / 2 * k1); k3 = rhs(t + h / 2, y + h / 2 * k2); k4 = rhs(t + h, y + h * k3)
                    yn = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
                if y[0] < 0.0 <= yn[0]:
                    spikes.append(t + h * (0.0 - y[0]) / (yn[0] - y[0]))
                vmax, vmin = max(vmax, yn[0]), min(vmin, yn[0])
                y, t = yn, t + h
            continue
        up = lambda t, y: y[0]  # noqa: E731
        up.direction = 1.0
        sol = solve_ivp(rhs, (a, b), y, method=solver, rtol=rtol, atol=atol, events=up if detect == "events" else None, dense_output=True)
        if detect == "events":
            spikes += [float(t) for t in sol.t_events[0]]
        else:  # first output-grid point above zero
            tt = np.arange(a, b, grid)
            vv = sol.sol(tt)[0]
            prev = np.concatenate([[y[0]], vv[:-1]])
            spikes += [float(tt[k]) for k in np.nonzero((prev < 0) & (vv >= 0))[0]]
        tt = np.linspace(a, b, int((b - a) / 0.004) + 2)
        vv = sol.sol(tt)[0]
        vmax, vmin = max(vmax, float(vv.max())), min(vmin, float(vv.min()))
        y = sol.y[:, -1]
    return {"spike_times_ms": [float(s) for s in spikes], "max_v_mV": float(vmax), "min_v_mV": float(vmin)}


def main(**kw):
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    json.dump(run(json.load(open(a.inp)), **kw), open(a.out, "w"))
