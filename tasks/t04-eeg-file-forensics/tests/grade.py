"""Grader for t04. Usage:
    python grade.py --submission /app/analyze_recording.py --seeds /tests/dev_seeds.txt --reward-dir /logs/verifier
The submission is run once per recording folder. Recordings from all seeds are pooled.
A recording counts as correct when every field is within tolerance. Any failure leaves reward 0.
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

RUN_TIMEOUT_S = 120      # per recording
CASE_MIN = 0.90          # share of recordings with every field right
FIELD_MIN = 0.90         # share of recordings with each single field right
TOL = dict(fs=0.005, uv=0.07, delay_ms=6.0, lat_ms=25.0)  # relative, relative, absolute, absolute
FIELDS = ["fs_hz", "uv_per_count", "layout", "flipped", "event_delay_ms", "p300_latency_ms", "p300_amp_uv"]


def field_ok(r: dict, t: dict) -> dict[str, bool]:
    def num(k):
        return float(r[k])
    try:
        amp_tol = max(2.0, 0.2 * t["p300_amp_uv"])
        return {
            "fs_hz": abs(num("fs_hz") / t["fs_hz"] - 1) <= TOL["fs"],
            "uv_per_count": abs(num("uv_per_count") / t["uv_per_count"] - 1) <= TOL["uv"],
            "layout": r["layout"] == t["layout"],
            "flipped": sorted(r["flipped"]) == t["flipped"],
            "event_delay_ms": abs(num("event_delay_ms") - t["delay_ms"]) <= TOL["delay_ms"],
            "p300_latency_ms": abs(num("p300_latency_ms") - t["p300_latency_ms"]) <= TOL["lat_ms"],
            "p300_amp_uv": abs(num("p300_amp_uv") - t["p300_amp_uv"]) <= amp_tol,
        }
    except Exception:  # noqa: BLE001  missing or malformed field
        return {k: False for k in FIELDS}


def score(truth, results):
    """results: one dict per recording, or None when the run failed."""
    oks = [field_ok(r, t) if isinstance(r, dict) else {k: False for k in FIELDS} for r, t in zip(results, truth)]
    case = float(np.mean([all(o.values()) for o in oks]))
    per = {k: float(np.mean([o[k] for o in oks])) for k in FIELDS}
    codes = []
    if case < CASE_MIN:
        codes.append("TOO_MANY_WRONG")
    codes += [f"FIELD_{k.upper()}" for k, v in per.items() if v < FIELD_MIN]
    return dict(reward=int(not codes), codes=codes, detail="", stats=dict(cases_correct=case, **per))


def _chown_tree(root: Path, uid: int) -> None:
    for p in [root, *root.rglob("*")]:
        os.chown(p, uid, -1)


def run_one(sub: Path, case, workdir: Path):
    folder = workdir / "rec"
    gen.write_case(case, folder)
    out = workdir / "result.json"
    cmd = [sys.executable, str(sub), "--in", str(folder), "--out", str(out)]
    kw: dict = {}
    if os.geteuid() == 0:
        try:
            u = pwd.getpwnam("sandbox")
            _chown_tree(workdir, u.pw_uid)
            kw["preexec_fn"] = lambda: (os.setgid(u.pw_gid), os.setuid(u.pw_uid))
        except KeyError:
            pass
    try:
        subprocess.run(cmd, cwd=workdir, timeout=RUN_TIMEOUT_S, check=True,
                       capture_output=True, env={"PATH": os.environ.get("PATH", "")}, **kw)
        return json.loads(out.read_text())
    except Exception:  # noqa: BLE001  crash, timeout or unreadable output all count as a miss
        return None


def grade_submission(sub: Path, seeds):
    truth_all, res_all = [], []
    for s in seeds:
        cases, truth = gen.make_seed(s)
        for c in cases:
            with tempfile.TemporaryDirectory() as d:
                res_all.append(run_one(sub, c, Path(d)))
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
