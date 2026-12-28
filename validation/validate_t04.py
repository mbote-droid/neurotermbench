"""Check the t04 grader: valid methods must pass, every planted bug must fail."""
import argparse
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tasks/t04-eeg-file-forensics/tests")); sys.path.insert(0, str(HERE))
import gen, grade, mutants_t04 as M  # noqa: E401,E402


def run(fn, seeds):
    truth_all, res_all = [], []
    for s in seeds:
        cases, truth = gen.make_seed(s)
        for c in cases:
            with tempfile.TemporaryDirectory() as d:
                gen.write_case(c, d)
                try:
                    res_all.append(fn(d))
                except Exception:  # a crash is a miss, as in the real grader
                    res_all.append(None)
        truth_all += truth
    return grade.score(truth_all, res_all)


ap = argparse.ArgumentParser()
ap.add_argument("--batches", type=int, default=3)
ap.add_argument("--per-batch", type=int, default=2)
ap.add_argument("--only", nargs="*")
a = ap.parse_args()
for name, fn in {**M.VALID, **M.MUTANTS}.items():
    if a.only and name not in a.only:
        continue
    want = int(name in M.VALID)
    t0 = time.time()
    outs = [run(fn, list(range(400 + b * a.per_batch, 400 + (b + 1) * a.per_batch))) for b in range(a.batches)]
    got = [o["reward"] for o in outs]
    s = outs[0]["stats"]
    print(("OK " if all(g == want for g in got) else "BAD"), f"{name:20s} want={want} got={got}",
          " ".join(f"{k.replace('p300_', '').replace('_per_count', '')[:6]}={v:.2f}" for k, v in s.items()),
          outs[0]["codes"][:4], f"({time.time()-t0:.0f}s)", flush=True)
