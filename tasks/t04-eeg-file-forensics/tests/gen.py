"""Hidden generator for t04. Lives in tests/, so the agent never sees it.

One case = one raw EEG recording as three files: recording.bin, header.txt, events.csv.
The header was typed by hand and is partly wrong. What is really true is only in the data:
  - the real sampling rate (the 50 Hz mains hum shows it),
  - the real microvolts per count (a 100 uV calibration square wave sits at the start),
  - the memory layout (interleaved or channel-major, the header does not say),
  - which electrodes are wired backwards (their calibration wave is upside down),
  - the delay between event marker and real stimulus onset (a photodiode channel shows it).
The result to report is the P300 peak (latency after real onset, amplitude) at Pz.
"""
from __future__ import annotations

import numpy as np
from scipy import signal

CASES_PER_SEED = 20
FS_SET = (250, 256, 500, 512)
NEAR = {250: 256, 256: 250, 500: 512, 512: 500}  # the easy-to-miss wrong header values
CH = ["Fz", "Cz", "Pz", "Oz", "C3", "C4", "STIM"]
EEG = CH[:6]
P3_GAIN = dict(Fz=0.45, Cz=0.8, Pz=1.0, Oz=0.5, C3=0.6, C4=0.6)
BLINK_GAIN = dict(Fz=1.0, Cz=0.35, Pz=0.06, Oz=0.1, C3=0.3, C4=0.3)
DUR_S = 200.0
CAL_S = 8.0           # calibration square wave, 10 Hz, +50 / -50 uV, starts positive at sample 0
SIGMA_S = 0.055       # width of the P300 bump
JITTER_S = 0.020      # trial-to-trial latency jitter
STIM_HIGH = 1000.0    # photodiode counts when the light is on


def _pink(rng, n, fs, rms):
    f = np.fft.rfftfreq(n, 1 / fs)
    spec = (rng.normal(size=f.size) + 1j * rng.normal(size=f.size)) / np.sqrt(np.maximum(f, 0.5))
    spec[0] = 0
    x = np.fft.irfft(spec, n)
    return x * rms / x.std()


def make_case(rng):
    fs = int(rng.choice(FS_SET))
    r = rng.random()
    fs_hdr = fs if r < 0.2 else (NEAR[fs] if r < 0.6 else int(rng.choice([f for f in FS_SET if f != fs and f != NEAR[fs]])))
    uvpc = float(rng.choice([0.0488, 0.0763, 0.1, 0.195, 0.25]))
    uvpc_hdr = uvpc * (1.0 if rng.random() < 0.2 else float(rng.choice([0.25, 0.5, 2.0, 4.0])))
    layout = str(rng.choice(["interleaved", "channel_major"]))
    flipped = [c for c in EEG if rng.random() < 0.2]
    if "Pz" not in flipped and rng.random() < 0.4:
        flipped.append("Pz")
    delay = float(rng.uniform(0.020, 0.090))
    lat = float(rng.uniform(0.30, 0.45))
    amp = float(rng.uniform(10.0, 16.0))
    mains = 50.0 + rng.normal(0, 0.02)
    hum = float(rng.uniform(5.0, 30.0))

    n = int(DUR_S * fs)
    t = np.arange(n) / fs
    # events: nominal markers, 50% targets (code 2), the rest standards (code 1)
    marks = [CAL_S + 2.0]
    while marks[-1] < DUR_S - 3.0:
        marks.append(marks[-1] + rng.uniform(0.8, 1.1))
    marks = np.array(marks[:-1])
    codes = np.where(rng.random(marks.size) < 0.5, 2, 1)
    onset = marks + delay + rng.normal(0, 0.002, marks.size)

    data = {}
    for c in EEG:
        x = _pink(rng, n, fs, 4.0) + rng.normal(0, 1.5, n)
        b = signal.butter(2, [8, 12], btype="band", fs=fs, output="sos")
        al = signal.sosfiltfilt(b, rng.normal(size=n))
        x += al * (8.0 if c == "Oz" else 4.0) / al.std()
        x += hum * np.sin(2 * np.pi * mains * t + rng.uniform(0, 6.28))
        if rng.random() < 0.2:
            x += 0.3 * hum * np.sin(2 * np.pi * 2 * mains * t + rng.uniform(0, 6.28))
        data[c] = x
    for bt in np.cumsum(rng.exponential(8.0, 40)):
        if bt < DUR_S - 1:
            g = 100.0 * np.exp(-0.5 * ((t - bt) / 0.075) ** 2)
            for c in EEG:
                data[c] += BLINK_GAIN[c] * g
    for o, cd in zip(onset, codes):
        i0, i1 = int((o - 0.3) * fs), int((o + 1.2) * fs)
        tt = t[i0:i1] - o
        n1 = -3.0 * np.exp(-0.5 * ((tt - 0.10) / 0.03) ** 2)
        if cd == 2:
            p3 = amp * rng.uniform(0.8, 1.2) * np.exp(-0.5 * ((tt - lat - rng.normal(0, JITTER_S)) / SIGMA_S) ** 2)
        else:
            p3 = 0.0 * tt
        for c in EEG:
            data[c][i0:i1] += n1 + P3_GAIN[c] * p3
    cal = np.where((np.floor(t[: int(CAL_S * fs)] * 20) % 2) == 0, 50.0, -50.0)
    for c in EEG:
        data[c][: cal.size] += cal
        if c in flipped:
            data[c] = -data[c]
    stim = rng.normal(0, 20.0, n)
    for o in onset:
        stim[int(round(o * fs)): int(round((o + 0.1) * fs))] += STIM_HIGH
    counts = np.stack([np.clip(np.round(data[c] / uvpc), -32768, 32767) for c in EEG] + [np.round(stim)]).astype("<i2")
    blob = (counts.T.ravel() if layout == "interleaved" else counts.ravel()).tobytes()
    header = "\n".join([
        "# typed by hand at the amplifier",
        f"sampling_rate_hz: {fs_hdr}",
        f"n_channels: {len(CH)}",
        "channels: " + ",".join(CH),
        f"resolution_uV_per_count: {uvpc_hdr:g}",
        "sample_format: int16 little-endian",
        "reference: linked mastoids",
        "mains_hz: 50",
    ]) + "\n"
    events = "sample,code\n" + "\n".join(f"{int(round(m * fs))},{int(c)}" for m, c in zip(marks, codes)) + "\n"
    amp_true = amp * SIGMA_S / np.sqrt(SIGMA_S ** 2 + JITTER_S ** 2)
    truth = dict(fs_hz=float(fs), uv_per_count=uvpc, layout=layout, flipped=sorted(flipped),
                 delay_ms=delay * 1000.0, p300_latency_ms=lat * 1000.0, p300_amp_uv=float(amp_true),
                 fs_header=fs_hdr, uv_header=float(uvpc_hdr))
    return (blob, header, events), truth


def make_seed(seed, n=CASES_PER_SEED):
    rng = np.random.default_rng(seed)
    cases, truth = [], []
    for _ in range(n):
        c, t = make_case(rng)
        cases.append(c); truth.append(t)
    return cases, truth


def write_case(case, folder):
    from pathlib import Path
    d = Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    blob, header, events = case
    (d / "recording.bin").write_bytes(blob)
    (d / "header.txt").write_text(header)
    (d / "events.csv").write_text(events)
