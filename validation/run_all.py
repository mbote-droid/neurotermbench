"""Run every task's planted-bug check and write docs/VALIDATION_REPORT.md.

For each task: the reference and at least one different valid method must pass, and every planted
bug must score 0. A BAD row means the grader is wrong, not the method.
"""
from __future__ import annotations

import datetime
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "docs" / "VALIDATION_REPORT.md"
RUNS = [
    ("t01-two-timescale-intervals", "validate_t01.py", ["--batches", "3", "--per-batch", "3"]),
    ("t02-mutual-information-bias", "validate_t02.py", ["--batches", "4", "--per-batch", "2"]),
    ("t03-pseudoreplication", "validate_t03.py", ["--batches", "6", "--per-batch", "2"]),
    ("t04-eeg-file-forensics", "validate_t04.py", ["--batches", "3", "--per-batch", "2"]),
    ("t05-spike-synchrony-at-scale", "validate_t05.py", ["--batches", "3", "--per-batch", "3"]),
    ("t06-hodgkin-huxley-solver-traps", "validate_t06.py", ["--batches", "3", "--per-batch", "2"]),
]

lines = ["# Validation report", "",
         f"Generated {datetime.date.today()} by validation/run_all.py. Each row is a method run on independent batches of hidden-style cases.",
         "`want` is what the grader should give: 1 for a valid method, 0 for a planted bug. `got` is the reward on each batch.", ""]
bad = 0
for task, script, args in RUNS:
    proc = subprocess.run([sys.executable, str(HERE / script), *args], capture_output=True, text=True)
    rows = [ln for ln in proc.stdout.splitlines() if ln[:3] in ("OK ", "BAD")]
    bad += sum(r.startswith("BAD") for r in rows)
    lines += [f"## {task}", "", "```", *rows, "```", ""]
    print(f"{task}: {len(rows)} methods, {sum(r.startswith('BAD') for r in rows)} bad", flush=True)
OUT.parent.mkdir(exist_ok=True)
OUT.write_text("\n".join(lines) + "\n")
print(f"wrote {OUT}")
sys.exit(1 if bad else 0)
