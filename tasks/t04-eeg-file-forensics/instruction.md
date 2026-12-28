`/app/data` has two raw EEG recordings, `example_1` and `example_2`, and `example_truth.json` with what is really true about them. Each folder holds `recording.bin`, `header.txt` and `events.csv`.

The samples are little-endian int16. The file does not say whether they are stored one sample at a time (channel 0, channel 1, ... for sample 0, then for sample 1, ...) or one channel at a time. `header.txt` was typed by hand and some of it is wrong. The mains is 50 Hz. The first 8 s of every EEG channel carry a calibration square wave, 10 Hz, +50 uV then -50 uV, starting positive at sample 0. An electrode wired backwards shows it upside down. `STIM` is a photodiode, it steps up when the stimulus really appears. `events.csv` has the sample of every marker (code 2 target, code 1 standard). The stimulus appears some time after its marker.

Write `/app/analyze_recording.py`, run as

    python /app/analyze_recording.py --in <folder> --out result.json

It writes

    {"fs_hz": 256.0, "uv_per_count": 0.0488, "layout": "interleaved", "flipped": ["Cz"],
     "event_delay_ms": 43.0, "p300_latency_ms": 380.0, "p300_amp_uv": 9.5}

`layout` is `"interleaved"` for the first storage order above and `"channel_major"` for the second. `flipped` lists the EEG channels wired backwards, empty if none. `event_delay_ms` is the usual delay from marker to real onset. The P300 is the positive peak between 250 and 600 ms after real onset in the average of the target trials at Pz, in uV, measured from the mean of the 200 ms before onset, with backwards channels corrected. Latency counts from real onset.

It is run on new recordings of the same kind, 2 minutes each. numpy and scipy only, no network.
