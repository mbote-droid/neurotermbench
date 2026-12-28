"""Run the oracle, the valid alternative and every mutant through the real scoring code.

    python validation/validate_task.py --seeds 1 2 3 --n 240
Prints one row per method. Valid methods must score 1, mutants 0.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = HERE.parents[0] / "tasks/t01-two-timescale-intervals/tests"
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(HERE))
import gen  # noqa: E402
import grade  # noqa: E402
import mutants_t01 as mutants  # noqa: E402


def run(method, seeds: list[int], n: int) -> dict:
    """Score one batch: all its seeds pooled, exactly like the real grader."""
    truth_all, res_all = [], []
    for seed in seeds:
        y, sigma, truth = gen.make_seed(seed, n)
        res_all += [method(gen.T, y[k], float(sigma[k])) for k in range(n)]
        truth_all += truth
    return grade.score(truth_all, res_all)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batches", type=int, default=3, help="number of independent batches")
    ap.add_argument("--per-batch", type=int, default=3, help="seeds pooled in each batch")
    ap.add_argument("--n", type=int, default=gen.CASES_PER_SEED)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    table = {**mutants.VALID, **mutants.MUTANTS}
    bad = 0
    for name, fn in table.items():
        if a.only and name not in a.only:
            continue
        want = 1 if name in mutants.VALID else 0
        t0 = time.time()
        outs = [run(fn, list(range(100 + b * a.per_batch, 100 + (b + 1) * a.per_batch)), a.n) for b in range(a.batches)]
        got = [o["reward"] for o in outs]
        ok = all(g == want for g in got)
        bad += not ok
        s = outs[0]["stats"]
        print(f"{'OK ' if ok else 'BAD'} {name:20s} want={want} got={got} "
              f"cov={s.get('coverage', float('nan')):.3f} pow={s.get('power', float('nan')):.2f} "
              f"hon={s.get('honesty', float('nan')):.2f} sharp={s.get('sharp_median_lnratio', float('nan')):.2f} "
              f"codes={outs[0]['codes']} ({time.time()-t0:.0f}s)", flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
