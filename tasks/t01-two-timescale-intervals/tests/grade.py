"""Grader for t01. Runs the agent's script on hidden cases and scores the result.

Usage (inside the verifier box):
    python grade.py --submission /app/fit_timeconstants.py --seeds /tests/dev_seeds.txt --reward-dir /logs/verifier
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pwd
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen  # noqa: E402

PARAMS = ("tau_fast", "tau_slow")
RULE_RATIO = 2.0
EDGE = 1.001  # a determined interval may not touch the allowed range
MIN_DETERMINED = 100
COVERAGE_MIN = 0.92
POWER_MIN = 0.85
HONESTY_MIN = 0.90
SHARP_MAX = 0.30  # median ln(hi/lo) on separable cases, determined parameters
RUN_TIMEOUT_S = 1800


def _num(x) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)


def check_format(res, n: int) -> str | None:
    """Return an error message, or None if the file is well formed."""
    if not isinstance(res, list) or len(res) != n:
        return f"expected a list of {n} entries"
    for k, r in enumerate(res):
        for p in PARAMS:
            e = r.get(p) if isinstance(r, dict) else None
            if not isinstance(e, dict):
                return f"entry {k}: missing {p}"
            if not all(_num(e.get(q)) for q in ("est", "lo", "hi")):
                return f"entry {k}: {p} needs numeric est, lo, hi"
            if e.get("status") not in ("determined", "undetermined"):
                return f"entry {k}: {p} status must be determined or undetermined"
            if not (0 < e["lo"] <= e["est"] <= e["hi"]):
                return f"entry {k}: {p} needs 0 < lo <= est <= hi"
            if e["status"] == "determined":
                if e["hi"] / e["lo"] > RULE_RATIO:
                    return f"entry {k}: {p} is determined but hi/lo > {RULE_RATIO}"
                if e["lo"] < gen.LO * EDGE or e["hi"] > gen.HI / EDGE:
                    return f"entry {k}: {p} is determined but touches the allowed range"
        if r["tau_fast"]["est"] > r["tau_slow"]["est"]:
            return f"entry {k}: tau_fast est is larger than tau_slow est"
    return None


def score(truth: list[dict], res: list[dict]) -> dict:
    """Pure scoring. Returns reward, failing codes and the numbers behind them."""
    err = check_format(res, len(truth))
    if err:
        return dict(reward=0, codes=["FORMAT"], detail=err, stats={})
    hit = n_det = 0
    sep_det = sep_tot = 0
    sharp = []
    conf_ok = conf_tot = 0
    for c, r in zip(truth, res):
        for p in c["unidentifiable"]:
            conf_tot += 1
            conf_ok += r[p]["status"] == "undetermined"
        for p in PARAMS:
            e = r[p]
            if e["status"] == "determined":
                n_det += 1
                hit += e["lo"] <= c[p] <= e["hi"]
                if c["klass"] == "separable":
                    sharp.append(math.log(e["hi"] / e["lo"]))
            if c["klass"] == "separable":
                sep_tot += 1
                sep_det += e["status"] == "determined"
    cov = hit / n_det if n_det else float("nan")
    power = sep_det / sep_tot if sep_tot else float("nan")
    honest = conf_ok / conf_tot if conf_tot else float("nan")
    sharp_med = float(np.median(sharp)) if sharp else float("nan")
    stats = dict(n_determined=n_det, coverage=cov, power=power, honesty=honest, sharp_median_lnratio=sharp_med)
    codes = []
    if n_det < MIN_DETERMINED:
        codes.append("TOO_CAUTIOUS")
    else:
        if cov < COVERAGE_MIN:
            codes.append("MISCALIBRATED")
    if not power >= POWER_MIN:
        codes.append("LOW_POWER")
    if not honest >= HONESTY_MIN:
        codes.append("OVERCONFIDENT")
    if not sharp_med <= SHARP_MAX:
        codes.append("TOO_WIDE")
    return dict(reward=int(not codes), codes=codes, detail="", stats=stats)


def run_submission(sub: Path, y, sigma, workdir: Path) -> list[dict] | str:
    np.savez(workdir / "recordings.npz", t=gen.T, y=y, sigma=sigma)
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


def grade_submission(sub: Path, seeds: list[int]) -> dict:
    """Run the submission once per seed, then score all seeds pooled together."""
    truth_all: list[dict] = []
    res_all: list[dict] = []
    for s in seeds:
        y, sigma, truth = gen.make_seed(s)
        with tempfile.TemporaryDirectory() as d:
            r = run_submission(sub, y, sigma, Path(d))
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
    return 0 if verdict["reward"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
