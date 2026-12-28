"""Grader for t03. Usage:
    python grade.py --submission /app/estimate_effect.py --seeds /tests/dev_seeds.txt --reward-dir /logs/verifier
Cases from all seeds are pooled before judging. Any failure leaves reward 0.
The width limit is relative to a reference interval that this grader computes itself.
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
import reference  # noqa: E402

RUN_TIMEOUT_S = 300
COVERAGE_MIN = 0.90
FALSE_POS_MAX = 0.12    # share of no-effect experiments whose interval excludes 0
WIDTH_RATIO_MAX = 1.25  # median width / reference width, checked for each design on its own
WIDTH_RATIO_MIN = 0.88  # an honest interval cannot be much narrower than the reference


def check_format(res, n):
    if not isinstance(res, list) or len(res) != n:
        return "FORMAT: need one entry per dataset"
    for i, r in enumerate(res):
        try:
            v = [float(r["effect"]), float(r["lo"]), float(r["hi"])]
        except Exception:  # noqa: BLE001
            return f"FORMAT: bad entry {i}"
        if not np.all(np.isfinite(v)) or not (v[1] <= v[0] <= v[2]):
            return f"FORMAT: entry {i} must satisfy lo <= effect <= hi"
    return None


def score(data, truth, res):
    bad = check_format(res, len(truth))
    if bad:
        return dict(reward=0, codes=["FORMAT"], detail=bad, stats={})
    lo = np.array([r["lo"] for r in res]); hi = np.array([r["hi"] for r in res])
    d = np.array([c["delta"] for c in truth]); null = np.array([c["null"] for c in truth])
    ref = [reference.one(*x) for x in data]
    rw = np.array([r["hi"] - r["lo"] for r in ref])
    ratio = (hi - lo) / rw
    des = np.array([c["design"] for c in truth])
    cov = float(np.mean((lo <= d) & (d <= hi)))
    fp = float(np.mean((lo[null] > 0) | (hi[null] < 0)))
    wb = float(np.median(ratio[des == "between"])); ww = float(np.median(ratio[des == "within"]))
    stats = dict(coverage=cov, false_pos=fp, width_between=wb, width_within=ww)
    codes = []
    if not cov >= COVERAGE_MIN:
        codes.append("MISCALIBRATED")
    if not fp <= FALSE_POS_MAX:
        codes.append("FALSE_POSITIVES")
    if not (wb <= WIDTH_RATIO_MAX and ww <= WIDTH_RATIO_MAX):
        codes.append("TOO_WIDE")
    if not (wb >= WIDTH_RATIO_MIN and ww >= WIDTH_RATIO_MIN):
        codes.append("TOO_NARROW")
    return dict(reward=int(not codes), codes=codes, detail="", stats=stats)


def run_submission(sub: Path, data, workdir: Path):
    np.savez(workdir / "recordings.npz", **gen.pack(data))
    out = workdir / "result.json"
    cmd = [sys.executable, str(sub), "--in", str(workdir / "recordings.npz"), "--out", str(out)]
    kw: dict = {}
    if os.geteuid() == 0:
        try:
            u = pwd.getpwnam("sandbox")
            for p in workdir.iterdir():
                os.chown(p, u.pw_uid, -1)
            os.chown(workdir, u.pw_uid, -1)
            kw["preexec_fn"] = lambda: (os.setgid(u.pw_gid), os.setuid(u.pw_uid))
        except KeyError:
            pass
    try:
        subprocess.run(cmd, cwd=workdir, timeout=RUN_TIMEOUT_S, check=True,
                       capture_output=True, env={"PATH": os.environ.get("PATH", "")}, **kw)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    except subprocess.CalledProcessError as e:
        return "CRASH: " + e.stderr.decode(errors="replace")[-300:]
    try:
        return json.loads(out.read_text())
    except Exception as e:  # noqa: BLE001
        return f"NO_OUTPUT: {e}"


def grade_submission(sub: Path, seeds):
    data_all, truth_all, res_all = [], [], []
    for s in seeds:
        data, truth = gen.make_seed(s)
        with tempfile.TemporaryDirectory() as d:
            r = run_submission(sub, data, Path(d))
        if not isinstance(r, list):
            return dict(reward=0, codes=[r.split(":")[0]], detail=r, stats={})
        data_all += data; truth_all += truth; res_all += r
    return score(data_all, truth_all, res_all)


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
