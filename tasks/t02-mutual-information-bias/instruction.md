Each file holds spike counts from several neurons. For neuron `i`, `stim_i` is the stimulus shown on each trial (0 to S-1, same number of trials per stimulus, 10 to 45) and `resp_i` is the spike count on that trial. `n_datasets` is the number of neurons. All stimuli are equally likely.

For every neuron, estimate the mutual information between stimulus and spike count, in bits, with a 95% interval. The true information is the one of the distribution the counts were drawn from, not of the sample you were given. Many of these neurons carry no information at all.

Write `/app/estimate_information.py`, called as

    python /app/estimate_information.py --in recordings.npz --out result.json

It writes a list, one entry per neuron: `{"mi": 0.42, "lo": 0.30, "hi": 0.55}`. lo <= mi <= hi <= 10.

`/app/data/example.npz` has 30 neurons, and `example_truth.json` has their true values. The script is run on 150 new neurons and gets 5 minutes. numpy and scipy only, no network.
