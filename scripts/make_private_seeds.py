"""Write hidden evaluation seeds for every task into tasks/*/tests/private_seeds.txt.

The files are git-ignored. Copy them into place before building the verifier images,
and keep them out of any public place. Without them the grader falls back to dev_seeds.txt.
"""
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for tests in sorted(ROOT.glob("tasks/*/tests")):
    seeds = [secrets.randbelow(10**9) + 1000 for _ in range(3)]
    (tests / "private_seeds.txt").write_text(" ".join(map(str, seeds)) + "\n")
    print(f"wrote {tests / 'private_seeds.txt'}")
