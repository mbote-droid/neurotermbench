"""Reference solution. Recover what the header got wrong from the data itself, then measure the P300.

layout   : the right one makes each channel smooth from sample to sample
fs       : the 50 Hz mains hum is a sharp line; where it lands on the header's axis gives the real rate
uV/count : the 100 uV calibration square wave at the start
flipped  : calibration wave upside down
delay    : first photodiode rise after each marker
P300     : target epochs at Pz, band-passed, baseline-corrected, averaged
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import ndimage, signal

MAINS = 50.0
CAL_S, CAL_AMP_UV = 8.0, 50.0


def read_header(path):
    h = {}
    for ln in Path(path).read_text().splitlines():
        if ":" in ln and not ln.startswith("#"):
            k, v = ln.split(":", 1)
            h[k.strip()] = v.strip()
    return h


def load(folder):
    folder = Path(folder)
    h = read_header(folder / "header.txt")
    names = h["channels"].split(",")
    c = len(names)
    raw = np.fromfile(folder / "recording.bin", dtype="<i2")
    n = raw.size // c
    inter = raw[: n * c].reshape(n, c).T.astype(float)
    major = raw[: n * c].reshape(c, n).astype(float)

    def roughness(a):
        x = a[0]
        return np.mean(np.abs(np.diff(x))) / x.std()

    layout = "interleaved" if roughness(inter) < roughness(major) else "channel_major"
    return h, names, (inter if layout == "interleaved" else major), layout


def real_fs(x, fs_hdr):
    n = x.size
    s = x[int(0.05 * n):]
    p = np.abs(np.fft.rfft((s - s.mean()) * np.hanning(s.size))) ** 2
    f = np.fft.rfftfreq(s.size, 1 / fs_hdr)
    k = ndimage.median_filter(p, size=401, mode="nearest")  # background that a sharp line cannot lift
    prom = p / np.maximum(k, 1e-12)
    ok = (f > 5) & (f < 0.48 * fs_hdr)
    prom = np.where(ok, prom, 0)
    # the lowest strong line: a 100 Hz harmonic can have more prominence on a pink background
    i = int(np.flatnonzero(prom >= 0.1 * prom.max())[0])
    i = i - 3 + int(np.argmax(prom[i - 3: i + 4])) if i > 3 else i
    y0, y1, y2 = np.log(p[i - 1: i + 2])
    f_app = f[i] + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) * (f[1] - f[0])
    return MAINS * fs_hdr / f_app


def calibration(x, fs):
    """Amplitude of the +/- square wave in counts (negative if the channel is upside down)."""
    n = int(CAL_S * fs)
    i = np.arange(n)
    sq = np.where(np.floor(i / fs * 20) % 2 == 0, 1.0, -1.0)
    X = np.column_stack([sq, np.ones(n), i / n])  # square wave, offset, slow drift
    return float(np.linalg.lstsq(X, x[:n], rcond=None)[0][0])


def refine_fs(x, fs0):
    """The hum fixes the rate to about 0.1 percent (the mains itself wanders a little). The calibration
    wave is exactly 10 Hz in real time, so the rate that makes it line up best over 8 s is sharper."""
    best, fs_best = -1.0, fs0
    for d in np.linspace(-0.002, 0.002, 81):
        f = fs0 * (1 + d)
        score = sum(abs(calibration(row, f)) for row in x)
        if score > best:
            best, fs_best = score, f
    return fs_best


def one(folder):
    h, names, data, layout = load(folder)
    fs_hdr = float(h["sampling_rate_hz"])
    eeg = [i for i, nm in enumerate(names) if nm != "STIM"]
    fs = real_fs(data[names.index("Cz")], fs_hdr)
    fs = refine_fs(data[eeg, :], fs)
    diffs = {names[i]: calibration(data[i], fs) for i in eeg}
    uvpc = CAL_AMP_UV / float(np.median(np.abs(list(diffs.values()))))
    flipped = sorted(nm for nm, d in diffs.items() if d < 0)

    stim = data[names.index("STIM")]
    thr = 0.5 * (np.percentile(stim, 50) + np.percentile(stim, 99))
    ev = np.genfromtxt(Path(folder) / "events.csv", delimiter=",", skip_header=1, dtype=int)
    edges, delays = [], []
    for s, code in ev:
        w = stim[s: s + int(0.3 * fs)]
        j = int(np.argmax(w > thr))
        if w[j] <= thr:
            edges.append(np.nan); delays.append(np.nan); continue
        frac = (thr - w[j - 1]) / (w[j] - w[j - 1]) if j > 0 else 0.0
        e = s + j - 1 + frac
        edges.append(e); delays.append((e - s) / fs * 1000.0)
    edges = np.array(edges); delays = np.array(delays)
    delay = float(np.nanmedian(delays))

    sos = signal.butter(4, [0.5, 20], btype="band", fs=fs, output="sos")
    x = signal.sosfiltfilt(sos, data[names.index("Pz")] * uvpc)
    if "Pz" in flipped:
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
        eps.append(ep - ep[:pre].mean())
    avg = np.mean(eps, axis=0)
    lo, hi = pre + int(0.25 * fs), pre + int(0.60 * fs)
    k = lo + int(np.argmax(avg[lo:hi]))
    return {"fs_hz": float(fs), "uv_per_count": float(uvpc), "layout": layout, "flipped": flipped,
            "event_delay_ms": delay, "p300_latency_ms": float((k - pre) / fs * 1000.0), "p300_amp_uv": float(avg[k])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    json.dump(one(a.inp), open(a.out, "w"))
