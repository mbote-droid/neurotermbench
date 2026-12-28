`/app/data/example.npz` has the spike times of 24 neurons recorded for 600 s: `times` (all spike times in seconds, neuron after neuron, sorted within each neuron), `offsets` (neuron `k` is `times[offsets[k]:offsets[k+1]]`) and `duration_s`. `example_truth.json` lists the pairs that really fire together on a fast scale.

Find those pairs. A pair fires together if spikes of the two neurons fall within a few ms of each other more often than their firing rates allow. The firing rates change slowly over time and many neurons share those changes. That is not synchrony. Report only pairs you believe, so that about 1 in 20 of the pairs you report is wrong.

Write `/app/find_synchrony.py`, run as

    python /app/find_synchrony.py --in spikes.npz --out result.json

It writes `{"pairs": [[0, 5], [2, 9]]}` with the smaller neuron number first.

It is run on new files of the same kind, but 1500 s long (about a million spikes). Each file gets 5 minutes and 3 GB of memory. numpy and scipy only, no network.
