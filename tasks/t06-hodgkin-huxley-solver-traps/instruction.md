`/app/data/example_model.json` describes a patch of squid axon membrane and a current injected into it. `example_truth.json` has the right answer for it.

The membrane follows the Hodgkin-Huxley equations, with V in mV, t in ms, rates in 1/ms and currents in uA/cm2:

    C dV/dt = I/area - gNa m^3 h (V - ENa) - gK n^4 (V - EK) - gL (V - EL)
    dx/dt = a_x (1 - x) - b_x x          for x = m, h, n

    a_m = 0.1 (V+40) / (1 - exp(-(V+40)/10))      b_m = 4 exp(-(V+65)/18)
    a_h = 0.07 exp(-(V+65)/20)                    b_h = 1 / (1 + exp(-(V+35)/10))
    a_n = 0.01 (V+55) / (1 - exp(-(V+55)/10))     b_n = 0.125 exp(-(V+65)/80)

These rates are for 6.3 C. At temperature T every rate is multiplied by 3^((T-6.3)/10). The conductances and C are not scaled. The model file gives the parameters, `area_um2` (membrane area, 1 um2 = 1e-8 cm2), `v0_mV`, and `protocol`, a list of `{"t_ms", "I_nA"}` meaning the injected current is I_nA (in nA) from t_ms until the next entry, and 0 after `duration_ms`. At t = 0, V = v0_mV and m, h, n sit at their steady state for that V.

Write `/app/simulate_membrane.py`, run as

    python /app/simulate_membrane.py --in model.json --out result.json

It writes `{"spike_times_ms": [...], "max_v_mV": x, "min_v_mV": y}`. A spike is an upward crossing of 0 mV, reported with its time. max and min are the highest and lowest V reached from 0 to `duration_ms`.

It is run on new models with other temperatures, start potentials, areas and protocols, 20 per run, 2 minutes each. A model counts as right if the number of spikes matches, every spike time is within 0.05 ms and max and min are within 1 mV. Nearly all of them have to be right. numpy and scipy only, no network.
