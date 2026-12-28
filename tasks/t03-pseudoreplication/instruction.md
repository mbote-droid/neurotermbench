Each file holds several experiments. In experiment `i`, neurons were recorded in a number of animals under condition 0 or condition 1. `animal_i`, `cond_i`, `session_i` and `value_i` give, for every neuron, its animal id, its condition, its recording session and one number (the change in log firing rate). `n_datasets` is the number of experiments. Animal ids are only meaningful inside one experiment.

For every experiment, estimate how much condition 1 raises the value compared with condition 0, for animals in general, and give a 95% interval. In some experiments each animal got one condition, in others animals got both, and a few animals lost one of them.

Write `/app/estimate_effect.py`, called as

    python /app/estimate_effect.py --in recordings.npz --out result.json

It writes a list with one entry per experiment: `{"effect": 0.4, "lo": 0.1, "hi": 0.7}`, with lo <= effect <= hi.

`/app/data/example.npz` has 30 experiments, and `example_truth.json` has the true effects. The script is run on 150 new experiments and gets 5 minutes. numpy and scipy only, no network.
