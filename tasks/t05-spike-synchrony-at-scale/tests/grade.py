"""Grader for t05. Usage:
    python grade.py --submission /app/find_synchrony.py --seeds /tests/dev_seeds.txt --reward-dir /logs/verifier
The submission runs once per dataset with a time limit and a memory limit. If any run crashes, runs out of
time or memory, or writes bad output, the reward is 0. Pairs from all datasets are pooled before judging.
"""
from __future__ import annotations

import argparse
import json
import os
import pwd
import resource
import subprocess
import sys
import tempfile
from pathlib import Path


sys.path.insert(0, str(Path(__file__).parent))
import gen  # noqa: E402

RUN_TIMEOUT_S = int(os.environ.get("NTB_TIMEOUT_S", "300"))  # only the grader's own environment can change this
MEM_LIMIT_BYTES = 3 * 1024 ** 3
PRECISION_MIN = 0.70   # share of reported pairs that are truly synchronous
RECALL_MIN = 0.55      # share of true pairs that are reported
MAX_REPORTED = 200     # far more than any honest answer; stops "report every pair"


def score(truth, reported):
    tp = fp = nt = 0
    for tr, rep in zip(truth, reported):
        t = {tuple(p) for p in tr}
        r = {tuple(sorted(p)) for p in rep}
        tp += len(t & r); fp += len(r - t); nt += len(t)
    n_rep = tp + fp
    precision = tp / n_rep if n_rep else 0.0
    recall = tp / nt if nt else 0.0
    codes = []
    if n_rep == 0 or precision < PRECISION_MIN:
        codes.append("TOO_MANY_FALSE_PAIRS")
    if recall < RECALL_MIN:
        codes.append("MISSED_PAIRS")
    return dict(reward=int(not codes), codes=codes, detail="",
                stats=dict(precision=precision, recall=recall, reported=n_rep, true_pairs=nt))


def _limits(uid=None, gid=None):
    def pre():
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT_BYTES, MEM_LIMIT_BYTES))
        if uid is not None:
            os.setgid(gid)
            os.setuid(uid)
    return pre


def run_one(sub: Path, case, workdir: Path):
    """Return the reported pairs, or a string naming what went wrong."""
    gen.write_case(case, workdir)
    out = workdir / "result.json"
    cmd = [sys.executable, str(sub), "--in", str(workdir / "spikes.npz"), "--out", str(out)]
    uid = gid = None
    if os.geteuid() == 0:
        try:
            u = pwd.getpwnam("sandbox")
            for p in [workdir, *workdir.iterdir()]:
                os.chown(p, u.pw_uid, -1)
            uid, gid = u.pw_uid, u.pw_gid
        except KeyError:
            pass
    env = {"PATH": os.environ.get("PATH", ""), "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    try:
        subprocess.run(cmd, cwd=workdir, timeout=RUN_TIMEOUT_S, check=True, capture_output=True, env=env,
                       preexec_fn=_limits(uid, gid))
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    except subprocess.CalledProcessError as e:
        tail = e.stderr.decode(errors="replace")[-300:]
        return "MEMORY" if "MemoryError" in tail else "CRASH: " + tail
    try:
        pairs = json.loads(out.read_text())["pairs"]
        if len(pairs) > MAX_REPORTED:
            return "TOO_MANY_REPORTED"
        return [[int(a), int(b)] for a, b in pairs]
    except Exception as e:  # noqa: BLE001
        return f"NO_OUTPUT: {e}"


def grade_submission(sub: Path, seeds):
    truth_all, rep_all = [], []
    for s in seeds:
        cases, truth = gen.make_seed(s)
        for c in cases:
            with tempfile.TemporaryDirectory() as d:
                r = run_one(sub, c, Path(d))
            if isinstance(r, str):  # fail closed on the first problem
                return dict(reward=0, codes=[r.split(":")[0]], detail=r, stats={})
            rep_all.append(r)
        truth_all += truth
    return score(truth_all, rep_all)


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
