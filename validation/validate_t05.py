"""Check the t05 grader. Each method is a script, run through the real grader with its time and memory limits.
Valid methods must score 1. Every planted bug must score 0."""
import argparse
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = HERE.parent / "tasks/t05-spike-synchrony-at-scale"
os.environ.setdefault("NTB_TIMEOUT_S", "40")  # the real limit is 300 s, a bug of cost is caught sooner here
sys.path.insert(0, str(T / "tests"))
import grade  # noqa: E402

METHODS = {
    "oracle": (T / "solution/find_synchrony.py", 1),
    "alternative": (HERE / "t05_methods/alternative.py", 1),
    "raw_poisson": (HERE / "t05_methods/raw_poisson.py", 0),
    "no_fdr": (HERE / "t05_methods/no_fdr.py", 0),
    "outer_memory": (HERE / "t05_methods/outer_memory.py", 0),
    "slow_jitter": (HERE / "t05_methods/slow_jitter.py", 0),
    "all_pairs": (HERE / "t05_methods/all_pairs.py", 0),
    "empty": (HERE / "t05_methods/empty.py", 0),
}
ap = argparse.ArgumentParser()
ap.add_argument("--batches", type=int, default=3)
ap.add_argument("--per-batch", type=int, default=2)
ap.add_argument("--only", nargs="*")
a = ap.parse_args()
os.environ["PYTHONPATH"] = str(HERE / "t05_methods")
for name, (path, want) in METHODS.items():
    if a.only and name not in a.only:
        continue
    t0 = time.time()
    outs = [grade.grade_submission(path, list(range(500 + b * a.per_batch, 500 + (b + 1) * a.per_batch))) for b in range(a.batches)]
    got = [o["reward"] for o in outs]
    s = outs[0]["stats"]
    print(("OK " if all(g == want for g in got) else "BAD"), f"{name:13s} want={want} got={got}",
          " ".join(f"{k}={v:.2f}" for k, v in s.items()), outs[0]["codes"][:3], f"({time.time()-t0:.0f}s)", flush=True)
