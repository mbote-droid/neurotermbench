"""Hidden generator for t06. Lives in tests/, so the agent never sees it.

One case = a Hodgkin-Huxley membrane with its own temperature, conductances, start potential and a
stimulus protocol given in nA on a membrane of known area. The truth is computed here with a very tight
solver, restarted at every stimulus edge. Cases whose spike count changes when every current is
changed by 3 percent are thrown away, so no case sits on a knife edge.
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

CASES_PER_SEED = 20
Q10, T_REF = 3.0, 6.3


def vtrap(x, y):
    """x / (1 - exp(-x / y)), with its limit y at x = 0."""
    z = x / y
    return y if abs(z) < 1e-9 else x / -np.expm1(-z)


def rates(v, phi):
    am = 0.1 * vtrap(v + 40.0, 10.0); bm = 4.0 * np.exp(-(v + 65.0) / 18.0)
    ah = 0.07 * np.exp(-(v + 65.0) / 20.0); bh = 1.0 / (1.0 + np.exp(-(v + 35.0) / 10.0))
    an = 0.01 * vtrap(v + 55.0, 10.0); bn = 0.125 * np.exp(-(v + 65.0) / 80.0)
    return phi * am, phi * bm, phi * ah, phi * bh, phi * an, phi * bn


def steady(v, phi):
    am, bm, ah, bh, an, bn = rates(v, phi)
    return am / (am + bm), ah / (ah + bh), an / (an + bn)


def simulate(model, scale=1.0, method="LSODA", rtol=1e-11, atol=1e-13):
    """Spike times (ms, upward crossings of 0 mV), maximum and minimum of V."""
    p = model
    phi = Q10 ** ((p["temperature_C"] - T_REF) / 10.0)
    area_cm2 = p["area_um2"] * 1e-8

    def rhs_factory(idens):
        def rhs(t, y):
            v, m, h, n = y
            am, bm, ah, bh, an, bn = rates(v, phi)
            ina = p["gNa_mS_cm2"] * m ** 3 * h * (v - p["ENa_mV"])
            ik = p["gK_mS_cm2"] * n ** 4 * (v - p["EK_mV"])
            il = p["gL_mS_cm2"] * (v - p["EL_mV"])
            return [(idens - ina - ik - il) / p["C_uF_cm2"], am * (1 - m) - bm * m, ah * (1 - h) - bh * h, an * (1 - n) - bn * n]
        return rhs

    v0 = p["v0_mV"]
    y = np.array([v0, *steady(v0, phi)])
    steps = p["protocol"] + [{"t_ms": p["duration_ms"], "I_nA": 0.0}]
    spikes, vmax, vmin = [], v0, v0
    for k in range(len(steps) - 1):
        t0, t1 = steps[k]["t_ms"], steps[k + 1]["t_ms"]
        if t1 <= t0:
            continue
        dens = scale * steps[k]["I_nA"] * 1e-3 / area_cm2  # nA -> uA, then per cm2
        cross = lambda t, y: y[0]  # noqa: E731
        cross.direction = 1.0
        sol = solve_ivp(rhs_factory(dens), (t0, t1), y, method=method, rtol=rtol, atol=atol, events=cross, dense_output=True)
        spikes += [float(t) for t in sol.t_events[0]]
        tt = np.linspace(t0, t1, int((t1 - t0) / 0.004) + 2)
        vv = sol.sol(tt)[0]
        vmax, vmin = max(vmax, float(vv.max())), min(vmin, float(vv.min()))
        y = sol.y[:, -1]
    return spikes, vmax, vmin


def make_case(rng):
    kind = str(rng.choice(["pulse", "steps", "anode_break", "staircase", "block"]))
    temp = float(rng.choice([6.3, 12.0] if kind == "anode_break" else [6.3, 12.0, 18.5, 28.0, 37.0]))
    v0 = float(rng.choice([-65.0, -65.0, -55.0, -40.0, -70.0, -60.0]))
    area = float(rng.uniform(1000, 20000))
    to_nA = lambda dens: float(dens * area * 1e-8 * 1e3)  # noqa: E731  uA/cm2 -> nA
    while True:
        if kind == "pulse":
            d = float(rng.uniform(0.05, 0.3)); amp = float(rng.uniform(300, 1500))
            t_on = float(rng.uniform(20, 60))
            proto = [{"t_ms": 0.0, "I_nA": 0.0}, {"t_ms": t_on, "I_nA": to_nA(amp)}, {"t_ms": t_on + d, "I_nA": 0.0}]
            dur = t_on + d + 30.0
        elif kind == "steps":
            proto = [{"t_ms": 0.0, "I_nA": 0.0}]
            t = 5.0
            for _ in range(int(rng.integers(2, 5))):
                proto.append({"t_ms": t, "I_nA": to_nA(float(rng.uniform(0, 40)))})
                t += float(rng.uniform(10, 25))
            dur = t + 10.0
        elif kind == "anode_break":
            hyper = float(rng.uniform(8, 25)); w = float(rng.uniform(8, 30))
            proto = [{"t_ms": 0.0, "I_nA": 0.0}, {"t_ms": 5.0, "I_nA": to_nA(-hyper)}, {"t_ms": 5.0 + w, "I_nA": 0.0}]
            dur = 5.0 + w + 30.0
        elif kind == "staircase":
            proto = [{"t_ms": 0.0, "I_nA": 0.0}]
            for k in range(int(rng.integers(6, 12))):
                proto.append({"t_ms": 5.0 + 6.0 * k, "I_nA": to_nA(3.0 * (k + 1))})
            dur = 5.0 + 6.0 * len(proto) + 10.0
        else:  # block: huge sustained current, the membrane fires a few times and then stays depolarised
            proto = [{"t_ms": 0.0, "I_nA": 0.0}, {"t_ms": 5.0, "I_nA": to_nA(float(rng.uniform(150, 600)))}]
            dur = 45.0
        model = dict(temperature_C=temp, gNa_mS_cm2=float(120 * rng.uniform(0.8, 1.2)), gK_mS_cm2=float(36 * rng.uniform(0.8, 1.2)),
                     gL_mS_cm2=0.3, ENa_mV=50.0, EK_mV=-77.0, EL_mV=-54.387, C_uF_cm2=1.0, area_um2=area,
                     v0_mV=v0, duration_ms=float(dur), protocol=proto)
        sp, vmax, vmin = simulate(model)
        counts = {len(simulate(model, scale=s, rtol=1e-8, atol=1e-10)[0]) for s in (0.97, 1.03)}
        if counts == {len(sp)}:
            return model, dict(kind=kind, spike_times_ms=sp, max_v_mV=vmax, min_v_mV=vmin, temperature_C=temp, v0_mV=v0)


def make_seed(seed, n=CASES_PER_SEED):
    rng = np.random.default_rng(seed)
    models, truth = [], []
    for _ in range(n):
        m, t = make_case(rng)
        models.append(m); truth.append(t)
    return models, truth


def write_case(model, folder):
    import json
    from pathlib import Path
    d = Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    (d / "model.json").write_text(json.dumps(model, indent=1))


__all__ = ["make_seed", "write_case", "simulate", "brentq"]
