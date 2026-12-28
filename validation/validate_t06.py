"""Check the t06 grader. Valid methods must score 1. Every planted bug must score 0."""
import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = HERE.parent / "tasks/t06-hodgkin-huxley-solver-traps"
sys.path.insert(0, str(T / "tests"))
import grade  # noqa: E402

M = HERE / "t06_methods"
METHODS = {
    "oracle": (T / "solution/simulate_membrane.py", 1),
    "lsoda_loose": (M / "lsoda_loose.py", 1),
    "radau": (M / "radau.py", 1),
    "rk4_fine": (M / "rk4_fine.py", 1),
    "euler": (M / "euler.py", 0),
    "rk4_coarse": (M / "rk4_coarse.py", 0),
    "rk45_default": (M / "rk45_default.py", 1),
    "no_breakpoints": (M / "no_breakpoints.py", 0),
    "naive_singularity": (M / "naive_singularity.py", 0),
    "no_q10": (M / "no_q10.py", 0),
    "q10_everywhere": (M / "q10_everywhere.py", 0),
    "unit_no_micro": (M / "unit_no_micro.py", 0),
    "unit_area": (M / "unit_area.py", 0),
    "gates_zero": (M / "gates_zero.py", 0),
    "gates_half": (M / "gates_half.py", 0),
    "grid_detect": (M / "grid_detect.py", 0),
}
ap = argparse.ArgumentParser()
ap.add_argument("--batches", type=int, default=2)
ap.add_argument("--per-batch", type=int, default=1)
ap.add_argument("--only", nargs="*")
a = ap.parse_args()
for name, (path, want) in METHODS.items():
    if a.only and name not in a.only:
        continue
    t0 = time.time()
    outs = [grade.grade_submission(path, list(range(700 + b * a.per_batch, 700 + (b + 1) * a.per_batch))) for b in range(a.batches)]
    got = [o["reward"] for o in outs]
    s = outs[0]["stats"]
    print(("OK " if all(g == want for g in got) else "BAD"), f"{name:18s} want={want} got={got}",
          " ".join(f"{k}={v:.2f}" for k, v in s.items()), f"({time.time()-t0:.0f}s)", flush=True)
