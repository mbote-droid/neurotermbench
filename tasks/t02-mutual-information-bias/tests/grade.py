"""Grader for t02. Usage:
    python grade.py --submission /app/estimate_information.py --seeds /tests/dev_seeds.txt --reward-dir /logs/verifier
Cases from all seeds are pooled before judging. Any failure leaves reward 0.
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

RUN_TIMEOUT_S = 300  # a heavy bootstrap loop will not finish
COVERAGE_MIN = 0.85
BIAS_MAX = 0.08      # bits, median error over cases with real information
FALSE_INFO_MAX = 0.10  # share of no-information cases whose interval excludes 0.03 bits
WIDTH_MAX = 0.80      # bits, median interval width


def check_format(res, n):
    if not isinstance(res, list) or len(res) != n:
        return "FORMAT: need one entry per dataset"
    for i, r in enumerate(res):
        try:
            v = [float(r["mi"]), float(r["lo"]), float(r["hi"])]
        except Exception:  # noqa: BLE001
            return f"FORMAT: bad entry {i}"
        if not np.all(np.isfinite(v)) or not (v[1] <= v[0] <= v[2]) or v[2] > 10:
            return f"FORMAT: entry {i} must satisfy lo <= mi <= hi <= 10"
    return None


def score(truth, res):
    bad = check_format(res, len(truth))
    if bad:
        return dict(reward=0, codes=["FORMAT"], detail=bad, stats={})
    mi = np.array([r["mi"] for r in res]); lo = np.array([r["lo"] for r in res]); hi = np.array([r["hi"] for r in res])
    tr = np.array([c["mi"] for c in truth]); null = np.array([c["klass"] == "null" for c in truth])
    real = ~null
    cov = float(np.mean((lo[real] <= tr[real]) & (tr[real] <= hi[real])))
    bias = float(np.median(mi[real] - tr[real]))  # median: estimates are clipped at 0, which lifts the mean for weak cases
    false_info = float(np.mean(lo[null] > 0.03))
    width = float(np.median(hi[real] - lo[real]))
    stats = dict(coverage=cov, bias=bias, false_info=false_info, width=width)
    codes = []
    if not cov >= COVERAGE_MIN:
        codes.append("MISCALIBRATED")
    if not abs(bias) <= BIAS_MAX:
        codes.append("BIASED")
    if not false_info <= FALSE_INFO_MAX:
        codes.append("FALSE_INFO")
    if not width <= WIDTH_MAX:
        codes.append("TOO_WIDE")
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
    truth_all, res_all = [], []
    for s in seeds:
        data, truth = gen.make_seed(s)
        with tempfile.TemporaryDirectory() as d:
            r = run_submission(sub, data, Path(d))
        if not isinstance(r, list):
            return dict(reward=0, codes=[r.split(":")[0]], detail=r, stats={})
        truth_all += truth
        res_all += r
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
