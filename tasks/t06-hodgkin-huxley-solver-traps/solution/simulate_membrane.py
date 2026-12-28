"""Reference solution. Integrate the membrane equations segment by segment, restarting at every stimulus edge
so that a short pulse cannot be stepped over. Spike times come from solver events on the 0 mV upward crossing.
The rate functions use the exact limit at the two removable singularities (V = -40 and V = -55 mV)."""
import argparse
import json

import numpy as np
from scipy.integrate import solve_ivp

Q10, T_REF = 3.0, 6.3


def vtrap(x, y):
    z = x / y
    return y if abs(z) < 1e-9 else x / -np.expm1(-z)


def rates(v, phi):
    am = 0.1 * vtrap(v + 40.0, 10.0); bm = 4.0 * np.exp(-(v + 65.0) / 18.0)
    ah = 0.07 * np.exp(-(v + 65.0) / 20.0); bh = 1.0 / (1.0 + np.exp(-(v + 35.0) / 10.0))
    an = 0.01 * vtrap(v + 55.0, 10.0); bn = 0.125 * np.exp(-(v + 65.0) / 80.0)
    return phi * am, phi * bm, phi * ah, phi * bh, phi * an, phi * bn


def run(p):
    phi = Q10 ** ((p["temperature_C"] - T_REF) / 10.0)
    area_cm2 = p["area_um2"] * 1e-8

    def make_rhs(dens):
        def rhs(t, y):
            v, m, h, n = y
            am, bm, ah, bh, an, bn = rates(v, phi)
            i_ion = (p["gNa_mS_cm2"] * m ** 3 * h * (v - p["ENa_mV"]) + p["gK_mS_cm2"] * n ** 4 * (v - p["EK_mV"])
                     + p["gL_mS_cm2"] * (v - p["EL_mV"]))
            return [(dens - i_ion) / p["C_uF_cm2"], am * (1 - m) - bm * m, ah * (1 - h) - bh * h, an * (1 - n) - bn * n]
        return rhs

    v0 = p["v0_mV"]
    am, bm, ah, bh, an, bn = rates(v0, phi)
    y = np.array([v0, am / (am + bm), ah / (ah + bh), an / (an + bn)])  # rest values for the start potential
    steps = p["protocol"] + [{"t_ms": p["duration_ms"], "I_nA": 0.0}]
    spikes, vmax, vmin = [], v0, v0
    for k in range(len(steps) - 1):
        t0, t1 = steps[k]["t_ms"], steps[k + 1]["t_ms"]
        if t1 <= t0:
            continue
        dens = steps[k]["I_nA"] * 1e-3 / area_cm2  # nA -> uA, per cm2
        up = lambda t, y: y[0]  # noqa: E731
        up.direction = 1.0
        sol = solve_ivp(make_rhs(dens), (t0, t1), y, method="LSODA", rtol=1e-9, atol=1e-11, events=up, dense_output=True)
        spikes += [float(t) for t in sol.t_events[0]]
        vv = sol.sol(np.linspace(t0, t1, int((t1 - t0) / 0.004) + 2))[0]
        vmax, vmin = max(vmax, float(vv.max())), min(vmin, float(vv.min()))
        y = sol.y[:, -1]
    return {"spike_times_ms": spikes, "max_v_mV": vmax, "min_v_mV": vmin}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    json.dump(run(json.load(open(a.inp))), open(a.out, "w"))
