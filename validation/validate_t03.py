"""Check the t03 grader: valid methods must pass, every planted bug must fail."""
import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tasks/t03-pseudoreplication/tests")); sys.path.insert(0, str(HERE))
import gen, grade, mutants_t03 as M  # noqa: E401,E402


def run(fn, seeds, n):
    D, T, R = [], [], []
    for s in seeds:
        data, truth = gen.make_seed(s, n)
        R += [fn(*x) for x in data]; D += data; T += truth
    return grade.score(D, T, R)


ap = argparse.ArgumentParser()
ap.add_argument("--batches", type=int, default=3)
ap.add_argument("--per-batch", type=int, default=2)
ap.add_argument("--n", type=int, default=150)
ap.add_argument("--only", nargs="*")
a = ap.parse_args()
for name, fn in {**M.VALID, **M.MUTANTS}.items():
    if a.only and name not in a.only:
        continue
    want = int(name in M.VALID)
    t0 = time.time()
    outs = [run(fn, list(range(300 + b * a.per_batch, 300 + (b + 1) * a.per_batch)), a.n) for b in range(a.batches)]
    got = [o["reward"] for o in outs]
    print(("OK " if all(g == want for g in got) else "BAD"), f"{name:27s} want={want} got={got}",
          " ".join(f"{k}={v:.2f}" for k, v in outs[0]["stats"].items()), outs[0]["codes"], f"({time.time()-t0:.0f}s)", flush=True)
