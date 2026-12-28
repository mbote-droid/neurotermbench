"""Valid and planted-bug methods for t04. Each takes a recording folder and returns the result dict."""
import sys
from pathlib import Path

import numpy as np
from scipy import signal

T = Path(__file__).resolve().parents[1] / "tasks/t04-eeg-file-forensics"
sys.path.insert(0, str(T / "solution"))
import analyze_recording as ref  # noqa: E402


def pipeline(folder, *, header_fs=False, header_uv=False, interleaved_only=False, no_flip=False,
             zero_delay=False, no_baseline=False, whole_epoch_peak=False, welch=False, thr_frac=0.5,
             lowpass=20.0):
    """The reference pipeline with switches. Each switch plants one bug, except the last three,
    which only change how a valid step is done."""
    folder = Path(folder)
    h = ref.read_header(folder / "header.txt")
    names = h["channels"].split(",")
    c = len(names)
    raw = np.fromfile(folder / "recording.bin", dtype="<i2")
    n = raw.size // c
    inter = raw[: n * c].reshape(n, c).T.astype(float)
    major = raw[: n * c].reshape(c, n).astype(float)
    if interleaved_only:
        layout, data = "interleaved", inter
    else:
        def rough(a):  # second differences, a different smoothness test from the reference
            x = a[0]
            return np.std(np.diff(x, 2)) / x.std()
        layout, data = ("interleaved", inter) if rough(inter) < rough(major) else ("channel_major", major)
    fs_hdr = float(h["sampling_rate_hz"])
    eeg = [i for i, nm in enumerate(names) if nm != "STIM"]
    if header_fs:
        fs = fs_hdr
    elif welch:
        x = data[names.index("Cz")]
        f, p = signal.welch(x, fs=fs_hdr, nperseg=2 ** 16, detrend="constant")
        back = np.median(p)
        ok = (f > 5) & (f < 0.48 * fs_hdr)
        pr = np.where(ok, p / back, 0)
        i = int(np.flatnonzero(pr >= 0.1 * pr.max())[0])
        i = i - 3 + int(np.argmax(pr[i - 3: i + 4]))
        y0, y1, y2 = np.log(p[i - 1: i + 2])
        fs = ref.MAINS * fs_hdr / (f[i] + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) * (f[1] - f[0]))
        fs = ref.refine_fs(data[eeg, :], fs)
    else:
        fs = ref.refine_fs(data[eeg, :], ref.real_fs(data[names.index("Cz")], fs_hdr))
    diffs = {names[i]: ref.calibration(data[i], fs) for i in eeg}
    uvpc = float(h["resolution_uV_per_count"]) if header_uv else ref.CAL_AMP_UV / float(np.median(np.abs(list(diffs.values()))))
    flipped = [] if no_flip else sorted(k for k, d in diffs.items() if d < 0)
    stim = data[names.index("STIM")]
    thr = np.percentile(stim, 50) + thr_frac * (np.percentile(stim, 99) - np.percentile(stim, 50))
    ev = np.genfromtxt(folder / "events.csv", delimiter=",", skip_header=1, dtype=int)
    edges, delays = [], []
    for s, _ in ev:
        w = stim[s: s + int(0.3 * fs)]
        j = int(np.argmax(w > thr))
        if w[j] <= thr:
            edges.append(np.nan); delays.append(np.nan); continue
        e = s + j - 1 + ((thr - w[j - 1]) / (w[j] - w[j - 1]) if j > 0 else 0.0)
        edges.append(e); delays.append((e - s) / fs * 1000.0)
    edges = np.array(edges)
    delay = 0.0 if zero_delay else float(np.nanmean(delays))
    if zero_delay:
        edges = np.array([float(s) for s, _ in ev])
    sos = signal.butter(4, [0.5, lowpass], btype="band", fs=fs, output="sos")
    x = signal.sosfiltfilt(sos, data[names.index("Pz")] * uvpc)
    if "Pz" in sorted(k for k, d in diffs.items() if d < 0) and not no_flip:
        x = -x
    pre, post = int(0.2 * fs), int(0.8 * fs)
    eps = []
    for e, (s, code) in zip(edges, ev):
        if code != 2 or np.isnan(e):
            continue
        i = int(round(e))
        if i - pre < 0 or i + post > x.size:
            continue
        ep = x[i - pre: i + post].copy()
        eps.append(ep if no_baseline else ep - ep[:pre].mean())
    avg = np.mean(eps, axis=0)
    lo, hi = (0, avg.size) if whole_epoch_peak else (pre + int(0.25 * fs), pre + int(0.60 * fs))
    k = lo + int(np.argmax(avg[lo:hi]))
    return {"fs_hz": float(fs), "uv_per_count": float(uvpc), "layout": layout, "flipped": flipped,
            "event_delay_ms": delay, "p300_latency_ms": float((k - pre) / fs * 1000.0), "p300_amp_uv": float(avg[k])}


def oracle(folder):
    return ref.one(folder)


def alternative(folder):
    """Valid: Welch spectrum, second-difference layout test, 40 percent photodiode threshold, mean delay, 30 Hz low-pass."""
    return pipeline(folder, welch=True, thr_frac=0.4, lowpass=30.0)


VALID = dict(oracle=oracle, alternative=alternative)
MUTANTS = dict(
    trust_header_fs=lambda f: pipeline(f, header_fs=True),
    trust_header_scale=lambda f: pipeline(f, header_uv=True),
    always_interleaved=lambda f: pipeline(f, interleaved_only=True),
    ignore_polarity=lambda f: pipeline(f, no_flip=True),
    markers_as_onsets=lambda f: pipeline(f, zero_delay=True),
    trust_everything=lambda f: pipeline(f, header_fs=True, header_uv=True, interleaved_only=True, no_flip=True, zero_delay=True),
    constants=lambda f: {"fs_hz": 250.0, "uv_per_count": 0.1, "layout": "interleaved", "flipped": [],
                         "event_delay_ms": 50.0, "p300_latency_ms": 375.0, "p300_amp_uv": 10.0},
    empty=lambda f: {},
)
