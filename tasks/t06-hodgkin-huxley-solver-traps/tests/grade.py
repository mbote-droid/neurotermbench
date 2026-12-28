"""Grader for t06. Usage:
    python grade.py --submission /app/simulate_membrane.py --seeds /tests/dev_seeds.txt --reward-dir /logs/verifier
The submission runs once per model file. A case is correct when the spike count matches, every spike time is
within 0.05 ms, and the highest and lowest potentials are within 1 mV. Cases from all seeds are pooled.
"""
from __future__ import annotations

import argparse
import json
import os
import pwd
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import gen  # noqa: E402

RUN_TIMEOUT_S = 120      # per model file
CASE_MIN = 0.95          # share of cases fully right
TIME_TOL_MS, V_TOL_MV = 0.05, 1.0


def case_ok(r, t):
    try:
        got = np.array(r["spike_times_ms"], float)
        want = np.array(t["spike_times_ms"], float)
        spikes = got.shape == want.shape and bool(np.all(np.abs(got - want) <= TIME_TOL_MS))
        ext = abs(float(r["max_v_mV"]) - t["max_v_mV"]) <= V_TOL_MV and abs(float(r["min_v_mV"]) - t["min_v_mV"]) <= V_TOL_MV
        return spikes, ext
    except Exception:  # noqa: BLE001  missing, malformed or NaN output
        return False, False


def score(truth, results):
    oks = [case_ok(r, t) if isinstance(r, dict) else (False, False) for r, t in zip(results, truth)]
    allok = float(np.mean([a and b for a, b in oks]))
    spikes = float(np.mean([a for a, _ in oks]))
    ext = float(np.mean([b for _, b in oks]))
    codes = [] if allok >= CASE_MIN else ["TOO_MANY_WRONG"]
    return dict(reward=int(not codes), codes=codes, detail="", stats=dict(cases_correct=allok, spikes_ok=spikes, extremes_ok=ext))


def run_one(sub: Path, model, workdir: Path):
    gen.write_case(model, workdir)
    out = workdir / "result.json"
    cmd = [sys.executable, str(sub), "--in", str(workdir / "model.json"), "--out", str(out)]
    kw: dict = {}
    if os.geteuid() == 0:
        try:
            u = pwd.getpwnam("sandbox")
            for p in [workdir, *workdir.iterdir()]:
                os.chown(p, u.pw_uid, -1)
            kw["preexec_fn"] = lambda: (os.setgid(u.pw_gid), os.setuid(u.pw_uid))
        except KeyError:
            pass
    try:
        subprocess.run(cmd, cwd=workdir, timeout=RUN_TIMEOUT_S, check=True, capture_output=True,
                       env={"PATH": os.environ.get("PATH", "")}, **kw)
        return json.loads(out.read_text())
    except Exception:  # noqa: BLE001  crash, timeout or unreadable output all count as a miss
        return None


def grade_submission(sub: Path, seeds):
    truth_all, res_all = [], []
    for s in seeds:
        models, truth = gen.make_seed(s)
        for m in models:
            with tempfile.TemporaryDirectory() as d:
                res_all.append(run_one(sub, m, Path(d)))
        truth_all += truth
    return score(truth_all, res_all)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission", required=True)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--reward-dir", default=None)
    a = ap.parse_args()
    seeds = [int(x) for x in Path(a.seeds).read_text().split()]
    verdict = grade_submission(Path(a.submission).resolve(), seeds)
    if a.reward_dir:
        Path(a.reward_dir).mkdir(parents=True, exist_ok=True)
        (Path(a.reward_dir) / "reward.txt").write_text(str(verdict["reward"]))
        (Path(a.reward_dir) / "verdict.json").write_text(json.dumps(verdict, indent=2, default=float))
    print(json.dumps(verdict, indent=2, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
