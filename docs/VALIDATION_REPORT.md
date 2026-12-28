# Validation report

Generated 2026-12-28 by validation/run_all.py. Each row is a method run on independent batches of hidden-style cases.
`want` is what the grader should give: 1 for a valid method, 0 for a planted bug. `got` is the reward on each batch.

## t01-two-timescale-intervals

```
OK  oracle               want=1 got=[1, 1, 1] cov=0.940 pow=0.99 hon=0.96 sharp=0.08 codes=[] (5s)
OK  bayes                want=1 got=[1, 1, 1] cov=0.955 pow=1.00 hon=0.98 sharp=0.08 codes=[] (15s)
OK  empty                want=0 got=[0, 0, 0] cov=nan pow=0.00 hon=1.00 sharp=nan codes=['TOO_CAUTIOUS', 'LOW_POWER', 'TOO_WIDE'] (0s)
OK  always_undetermined  want=0 got=[0, 0, 0] cov=nan pow=0.00 hon=1.00 sharp=nan codes=['TOO_CAUTIOUS', 'LOW_POWER', 'TOO_WIDE'] (6s)
OK  overconfident        want=0 got=[0, 0, 0] cov=0.574 pow=1.00 hon=0.00 sharp=0.10 codes=['MISCALIBRATED', 'OVERCONFIDENT'] (5s)
OK  wrong_cutoff         want=0 got=[0, 0, 0] cov=0.647 pow=0.98 hon=0.79 sharp=0.04 codes=['MISCALIBRATED', 'OVERCONFIDENT'] (6s)
OK  swapped              want=0 got=[0, 0, 0] cov=nan pow=nan hon=nan sharp=nan codes=['FORMAT'] (6s)
OK  wald                 want=0 got=[0, 0, 0] cov=0.896 pow=1.00 hon=0.71 sharp=0.08 codes=['MISCALIBRATED', 'OVERCONFIDENT'] (38s)
OK  single_exponential   want=0 got=[0, 0, 0] cov=0.066 pow=1.00 hon=0.00 sharp=0.09 codes=['MISCALIBRATED', 'OVERCONFIDENT'] (3s)
```

## t02-mutual-information-bias

```
OK  oracle            want=1 got=[1, 1, 1, 1] coverage=0.957 bias=0.033 false_info=0.053 width=0.603 [] (92s)
OK  other_extrapolation want=1 got=[1, 1, 1, 1] coverage=0.981 bias=0.012 false_info=0.026 width=0.735 [] (47s)
OK  jackknife         want=0 got=[0, 0, 0, 0] coverage=0.988 bias=0.060 false_info=0.000 width=0.935 ['TOO_WIDE'] (12s)
OK  plugin            want=0 got=[0, 0, 0, 0] coverage=0.019 bias=0.423 false_info=1.000 width=0.284 ['MISCALIBRATED', 'BIASED', 'FALSE_INFO'] (4s)
OK  miller_madow      want=0 got=[0, 0, 0, 0] coverage=0.728 bias=-0.032 false_info=0.026 width=0.236 ['MISCALIBRATED'] (4s)
OK  shuffle_subtract  want=0 got=[0, 0, 0, 0] coverage=0.691 bias=-0.061 false_info=0.000 width=0.228 ['MISCALIBRATED'] (4s)
OK  overconfident     want=0 got=[0, 0, 0, 0] coverage=0.093 bias=0.047 false_info=0.474 width=0.020 ['MISCALIBRATED', 'FALSE_INFO'] (104s)
OK  zero              want=0 got=[0, 0, 0, 0] coverage=0.259 bias=-0.151 false_info=0.000 width=0.050 ['MISCALIBRATED', 'BIASED'] (1s)
OK  always_wide       want=0 got=[0, 0, 0, 0] coverage=1.000 bias=0.980 false_info=0.000 width=2.585 ['BIASED', 'TOO_WIDE'] (1s)
OK  impossible        want=0 got=[0, 0, 0, 0]  ['FORMAT'] (91s)
```

## t03-pseudoreplication

```
OK  oracle                      want=1 got=[1, 1, 1, 1, 1, 1] coverage=0.93 false_pos=0.08 width_between=1.00 width_within=1.00 [] (1s)
OK  studentized_bootstrap       want=1 got=[1, 1, 1, 1, 1, 1] coverage=0.94 false_pos=0.07 width_between=1.19 width_within=1.09 [] (13s)
OK  neuron_weighted             want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.85 false_pos=0.15 width_between=0.78 width_within=0.82 ['MISCALIBRATED', 'FALSE_POSITIVES', 'TOO_NARROW'] (1s)
OK  session_bootstrap           want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.82 false_pos=0.17 width_between=0.55 width_within=0.96 ['MISCALIBRATED', 'FALSE_POSITIVES', 'TOO_NARROW'] (9s)
OK  nested_bootstrap            want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.90 false_pos=0.10 width_between=0.82 width_within=0.85 ['TOO_NARROW'] (63s)
OK  naive_pooled                want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.49 false_pos=0.46 width_between=0.29 width_within=0.44 ['MISCALIBRATED', 'FALSE_POSITIVES', 'TOO_NARROW'] (1s)
OK  neuron_bootstrap            want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.48 false_pos=0.48 width_between=0.29 width_within=0.43 ['MISCALIBRATED', 'FALSE_POSITIVES', 'TOO_NARROW'] (16s)
OK  animal_bootstrap_percentile want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.88 false_pos=0.13 width_between=0.75 width_within=0.73 ['MISCALIBRATED', 'FALSE_POSITIVES', 'TOO_NARROW'] (10s)
OK  ignore_pairing              want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.95 false_pos=0.06 width_between=1.00 width_within=1.52 ['TOO_WIDE'] (1s)
OK  z_not_t                     want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.91 false_pos=0.09 width_between=0.85 width_within=0.76 ['TOO_NARROW'] (1s)
OK  always_zero                 want=0 got=[0, 0, 0, 0, 0, 0] coverage=0.38 false_pos=0.00 width_between=0.03 width_within=0.05 ['MISCALIBRATED', 'TOO_NARROW'] (1s)
OK  very_wide                   want=0 got=[0, 0, 0, 0, 0, 0] coverage=1.00 false_pos=0.00 width_between=54.62 width_within=100.48 ['TOO_WIDE'] (1s)
```

## t04-eeg-file-forensics

```
OK  oracle               want=1 got=[1, 1, 1] cases_=1.00 fs_hz=1.00 uv=1.00 layout=1.00 flippe=1.00 event_=1.00 latenc=1.00 amp_uv=1.00 [] (17s)
OK  alternative          want=1 got=[1, 1, 1] cases_=1.00 fs_hz=1.00 uv=1.00 layout=1.00 flippe=1.00 event_=1.00 latenc=1.00 amp_uv=1.00 [] (18s)
OK  trust_header_fs      want=0 got=[0, 0, 0] cases_=0.07 fs_hz=0.07 uv=0.07 layout=1.00 flippe=0.12 event_=0.62 latenc=0.10 amp_uv=0.25 ['TOO_MANY_WRONG', 'FIELD_FS_HZ', 'FIELD_UV_PER_COUNT', 'FIELD_FLIPPED'] (9s)
OK  trust_header_scale   want=0 got=[0, 0, 0] cases_=0.20 fs_hz=1.00 uv=0.20 layout=1.00 flippe=1.00 event_=1.00 latenc=1.00 amp_uv=0.20 ['TOO_MANY_WRONG', 'FIELD_UV_PER_COUNT', 'FIELD_P300_AMP_UV'] (15s)
OK  always_interleaved   want=0 got=[0, 0, 0] cases_=0.50 fs_hz=0.50 uv=0.50 layout=0.50 flippe=0.50 event_=0.50 latenc=0.57 amp_uv=0.50 ['TOO_MANY_WRONG', 'FIELD_FS_HZ', 'FIELD_UV_PER_COUNT', 'FIELD_LAYOUT'] (14s)
OK  ignore_polarity      want=0 got=[0, 0, 0] cases_=0.23 fs_hz=1.00 uv=1.00 layout=1.00 flippe=0.23 event_=1.00 latenc=0.55 amp_uv=0.55 ['TOO_MANY_WRONG', 'FIELD_FLIPPED', 'FIELD_P300_LATENCY_MS', 'FIELD_P300_AMP_UV'] (16s)
OK  markers_as_onsets    want=0 got=[0, 0, 0] cases_=0.00 fs_hz=1.00 uv=1.00 layout=1.00 flippe=1.00 event_=0.00 latenc=0.10 amp_uv=1.00 ['TOO_MANY_WRONG', 'FIELD_EVENT_DELAY_MS', 'FIELD_P300_LATENCY_MS'] (15s)
OK  trust_everything     want=0 got=[0, 0, 0] cases_=0.00 fs_hz=0.07 uv=0.20 layout=0.50 flippe=0.23 event_=0.00 latenc=0.07 amp_uv=0.03 ['TOO_MANY_WRONG', 'FIELD_FS_HZ', 'FIELD_UV_PER_COUNT', 'FIELD_LAYOUT'] (9s)
OK  constants            want=0 got=[0, 0, 0] cases_=0.00 fs_hz=0.20 uv=0.17 layout=0.50 flippe=0.23 event_=0.12 latenc=0.35 amp_uv=0.53 ['TOO_MANY_WRONG', 'FIELD_FS_HZ', 'FIELD_UV_PER_COUNT', 'FIELD_LAYOUT'] (8s)
OK  empty                want=0 got=[0, 0, 0] cases_=0.00 fs_hz=0.00 uv=0.00 layout=0.00 flippe=0.00 event_=0.00 latenc=0.00 amp_uv=0.00 ['TOO_MANY_WRONG', 'FIELD_FS_HZ', 'FIELD_UV_PER_COUNT', 'FIELD_LAYOUT'] (8s)
```

## t05-spike-synchrony-at-scale

```
OK  oracle        want=1 got=[1, 1, 1] precision=0.92 recall=0.83 reported=65.00 true_pairs=72.00 [] (94s)
OK  alternative   want=1 got=[1, 1, 1] precision=0.93 recall=0.78 reported=60.00 true_pairs=72.00 [] (684s)
OK  raw_poisson   want=0 got=[0, 0, 0] precision=0.03 recall=0.47 reported=1180.00 true_pairs=72.00 ['TOO_MANY_FALSE_PAIRS', 'MISSED_PAIRS'] (60s)
OK  no_fdr        want=0 got=[0, 0, 0] precision=0.34 recall=0.96 reported=204.00 true_pairs=72.00 ['TOO_MANY_FALSE_PAIRS'] (99s)
OK  outer_memory  want=0 got=[0, 0, 0]  ['MEMORY'] (11s)
OK  slow_jitter   want=0 got=[0, 0, 0]  ['TIMEOUT'] (130s)
OK  all_pairs     want=0 got=[0, 0, 0]  ['TOO_MANY_REPORTED'] (13s)
OK  empty         want=0 got=[0, 0, 0] precision=0.00 recall=0.00 reported=0.00 true_pairs=72.00 ['TOO_MANY_FALSE_PAIRS', 'MISSED_PAIRS'] (45s)
```

## t06-hodgkin-huxley-solver-traps

```
OK  oracle             want=1 got=[1, 1, 1] cases_correct=1.00 spikes_ok=1.00 extremes_ok=1.00 (76s)
OK  lsoda_loose        want=1 got=[1, 1, 1] cases_correct=1.00 spikes_ok=1.00 extremes_ok=1.00 (76s)
OK  radau              want=1 got=[1, 1, 1] cases_correct=1.00 spikes_ok=1.00 extremes_ok=1.00 (139s)
OK  rk4_fine           want=1 got=[1, 1, 1] cases_correct=1.00 spikes_ok=1.00 extremes_ok=1.00 (144s)
OK  euler              want=0 got=[0, 0, 0] cases_correct=0.53 spikes_ok=0.95 extremes_ok=0.53 (74s)
OK  rk4_coarse         want=0 got=[0, 0, 0] cases_correct=0.47 spikes_ok=0.75 extremes_ok=0.47 (77s)
OK  rk45_default       want=1 got=[1, 1, 1] cases_correct=1.00 spikes_ok=1.00 extremes_ok=1.00 (82s)
OK  no_breakpoints     want=0 got=[0, 0, 0] cases_correct=0.85 spikes_ok=0.90 extremes_ok=0.93 (85s)
OK  naive_singularity  want=0 got=[0, 0, 0] cases_correct=0.70 spikes_ok=0.70 extremes_ok=0.70 (83s)
OK  no_q10             want=0 got=[0, 0, 0] cases_correct=0.33 spikes_ok=0.53 extremes_ok=0.33 (82s)
OK  q10_everywhere     want=0 got=[0, 0, 0] cases_correct=0.33 spikes_ok=0.53 extremes_ok=0.35 (110s)
OK  unit_no_micro      want=0 got=[0, 0, 0] cases_correct=0.00 spikes_ok=0.05 extremes_ok=0.00 (91s)
OK  unit_area          want=0 got=[0, 0, 0] cases_correct=0.00 spikes_ok=0.05 extremes_ok=0.03 (89s)
OK  gates_zero         want=0 got=[0, 0, 0] cases_correct=0.47 spikes_ok=0.50 extremes_ok=0.72 (87s)
OK  gates_half         want=0 got=[0, 0, 0] cases_correct=0.20 spikes_ok=0.25 extremes_ok=0.68 (90s)
OK  grid_detect        want=0 got=[0, 0, 0] cases_correct=0.47 spikes_ok=0.47 extremes_ok=1.00 (81s)
```

