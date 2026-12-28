# Lessons from building the tasks

These are findings from calibrating each grader. They explain why the checks are what they are.

## t01 two timescales

- The usual curve-fit error bars (from the covariance matrix) are symmetric, and they say a time constant is known when it is not. Intervals from the profile of the likelihood are right. The grader tells them apart by coverage on cases where the truth is known.
- The first reference covered the truth only 86% of the time. On clean traces the interval was narrower than the grid spacing. A second, finer grid around the first interval fixed it. A grader needs a reference that is itself calibrated.
- Whether a parameter is "determined" needs a rule the instruction can state (hi/lo at most 2, away from the range limits).
- Judging each seed alone made a valid method fail one seed in three. Pooling the seeds fixed that.
- Honesty is checked per parameter, not per trace. A trace can pin down one time constant and not the other.

## t02 mutual information

- The plug-in estimate is biased up by about (R-1)(S-1)/(2N ln 2) bits. On neurons with no information it still reports about 0.3 bits.
- With small counts, Miller-Madow and shuffle-subtract pass. The task was too easy. With large counts and few trials, nothing works, including the reference. The task has a narrow useful middle.
- Extrapolating information against 1/N from sub-samples works in the middle. A quadratic fit needs sub-samples that are not too small, or it blows up. Clip to the range 0 to log2(S).
- Gating on mean bias blamed a good method, because clipping at 0 lifts weak cases. The coverage of the interval and the false-information rate separate good methods from bad ones.
- A bug in the truth code (0 times infinity from denormal numbers) made some true values infinite. Check the truth code on its own.
- A time limit of 5 minutes stops brute-force bootstraps.

## t03 pseudoreplication

- Pooling neurons gives 50% coverage and about 50% false positives.
- A percentile bootstrap over few animals, and a normal quantile in place of t, each look acceptable on coverage alone. A "too narrow compared with a reference" gate and the false-positive rate catch them.
- The popular nested bootstrap (animals, then sessions, then neurons) came out too narrow here, not too wide as expected.
- Within-animal designs need pairing. Ignoring it gives valid but far too wide intervals. That needs a "too wide" gate for each design separately.
- Weighting animals by how many neurons they gave is biased when the animals with the largest effects also gave the most neurons.
- Fewer animals (3 to 7 per group) made the weak methods clearly fail.

## t04 EEG file forensics

- Each hidden fact gets its own field in the result: rate, scale, layout, polarity, delay, then the P300. A method that trusts the header fails a different set of fields from one that ignores polarity, so the verdict says which trap caught it.
- The mains hum gives the real rate only if the right line is picked. On a pink-noise background a 100 Hz harmonic can have more prominence than the 50 Hz line. Taking the lowest strong line fixed it.
- A moving-average background lets a sharp line lift its own background, which caps its prominence. A median filter does not.
- The hum fixes the rate to about 0.1 percent, because the mains itself wanders a little. That is enough for the rate field, but not for lining up an 8 s calibration wave, where 0.07 percent of drift cost 5 to 10 percent of its measured amplitude. Searching for the rate that lines the calibration wave up best fixed it.
- Even with 100 target trials, the peak of a broad bump moves by about 10 ms because of slow background noise. The latency tolerance (25 ms) comes from the reference's own error. The tight checks are on the rate and the delay fields.
- Taking the peak over the whole epoch instead of 250 to 600 ms was not a bug here, because the P300 is the largest peak. A planted bug must change the answer, so it was removed from the bug list.

## t05 spike synchrony at scale

- Shared slow signals with a sharp cusp (Ornstein-Uhlenbeck) break the central-versus-flank baseline and the reference reported many false pairs (precision 0.28). Smooth shared signals fixed it. The test was then checked on null data: 4.3 percent of p-values were under 0.05 and 0.9 percent under 0.01.
- Precision of the reference moved between 0.81 and 0.97 across batches of 6 datasets. The gates were set to precision 0.70 and recall 0.55, with 3 datasets per seed, so a good method does not fail by luck.
- Counting with searchsorted needs no pair list. Building all pairwise differences needs about 16 GB. The 3 GiB memory limit and the 5 minute limit catch that, and a slow jitter-based method times out.
- A raw Poisson test (precision 0.03) and no FDR control (0.34) are caught by the precision gate. Reporting every pair is caught by a cap on the number of pairs.

## t06 Hodgkin-Huxley solver traps

- Restarting the solver at every stimulus edge and taking spike times from event roots makes even loose RK45 (rtol 1e-3) pass. Default tolerance is not a bug by itself. It was moved to the valid list.
- The pulse trap needs short pulses (0.05 to 0.3 ms) that arrive after a long quiet stretch, when an adaptive solver has grown its step. With longer pulses and early onset the no-restart solver stepped right onto them and passed. After the change it gets 0.90, below the 0.95 gate.
- Spike times read off a 0.1 ms output grid fail the 0.05 ms tolerance. Euler at 0.01 ms gets every spike count right but the peak values wrong, so the max and min fields matter.
- A wrong Q10 (none, or on the conductances too), a wrong unit (nA to uA/cm2) and wrong starting gates each fail clearly (case-correct share 0.0 to 0.45).
- The truth uses LSODA with rtol 1e-11. It matched Radau exactly and is about 10 times faster. Cases whose spike count changes when every current moves by 3 percent are thrown away.
- Anode break only spikes at low temperature, so those cases use 6.3 and 12 C.
