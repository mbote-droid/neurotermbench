"""Check the t02 grader: valid methods must pass, every planted bug must fail."""
import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = HERE.parent / "tasks/t02-mutual-information-bias/tests"
sys.path.insert(0, str(T)); sys.path.insert(0, str(HERE))
import gen, grade, mutants_t02 as M  # noqa: E401,E402


def run(fn, seeds, n):
    truth_all, res_all = [], []
    for s in seeds:
        data, truth = gen.make_seed(s, n)
        res_all += [fn(a, b) for a, b in data]
        truth_all += truth
    return grade.score(truth_all, res_all)


ap = argparse.ArgumentParser()
ap.add_argument("--batches", type=int, default=2)
ap.add_argument("--per-batch", type=int, default=2)
ap.add_argument("--n", type=int, default=100)
ap.add_argument("--only", nargs="*")
a = ap.parse_args()
for name, fn in {**M.VALID, **M.MUTANTS}.items():
    if a.only and name not in a.only:
        continue
    want = int(name in M.VALID)
    t0 = time.time()
    outs = [run(fn, list(range(200 + b * a.per_batch, 200 + (b + 1) * a.per_batch)), a.n) for b in range(a.batches)]
    got = [o["reward"] for o in outs]
    s = outs[0]["stats"]
    print(("OK " if all(g == want for g in got) else "BAD"), f"{name:17s} want={want} got={got}",
          " ".join(f"{k}={v:.3f}" for k, v in s.items()), outs[0]["codes"], f"({time.time()-t0:.0f}s)", flush=True)
