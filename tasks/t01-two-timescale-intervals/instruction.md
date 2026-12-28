After a current step ends, a neuron's voltage decays as two exponentials plus Gaussian noise. `/app/data/example.npz` has 40 such traces: `t` in ms, `y` (40 x 200), and `sigma`, the known noise sd of each trace. The true values are in `example_truth.json`.

Write `/app/fit_timeconstants.py` so that

    python /app/fit_timeconstants.py --in recordings.npz --out result.json

reads a file like the example and writes a 95% interval for both decay times of every trace. tau_fast < tau_slow, and both lie between 0.5 and 200 ms. Output is a list with one entry per trace:

    {"tau_fast": {"est": 3.1, "lo": 2.7, "hi": 3.6, "status": "determined"},
     "tau_slow": {"est": 24.0, "lo": 19.0, "hi": 31.0, "status": "determined"}}

Say "determined" only if the trace really fixes that time constant: hi/lo must be at most 2 and the interval can't touch 0.5 or 200. If not, write "undetermined" and still give your best interval.

It will be run on new traces of the same kind, 30 minutes per file. numpy and scipy only, no network.
