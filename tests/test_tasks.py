"""Checks that run on every task. The slow ones grade each reference solution end to end."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_layout  # noqa: E402

TASKS = sorted(p.name for p in (ROOT / "tasks").iterdir() if p.is_dir())


def _artifact(task: str) -> str:
    import re
    m = re.search(r'artifacts = \["/app/([^"]+)"\]', (ROOT / "tasks" / task / "task.toml").read_text())
    assert m
    return m.group(1)


def _load_gen(task: str):
    spec = importlib.util.spec_from_file_location(f"gen_{task.replace('-', '_')}", ROOT / "tasks" / task / "tests/gen.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _grade(task: str, submission: Path, seeds: str) -> dict:
    with tempfile.TemporaryDirectory() as d:
        seed_file = Path(d) / "seeds.txt"
        seed_file.write_text(seeds)
        subprocess.run(
            [sys.executable, str(ROOT / "tasks" / task / "tests/grade.py"), "--submission", str(submission),
             "--seeds", str(seed_file), "--reward-dir", d],
            check=False, capture_output=True, text=True)
        return json.loads((Path(d) / "verdict.json").read_text())


def test_layout():
    assert check_layout.problems() == []


def _same(x, y) -> bool:
    if isinstance(x, dict):
        return x.keys() == y.keys() and all(_same(x[k], y[k]) for k in x)
    if isinstance(x, (list, tuple)):
        return len(x) == len(y) and all(_same(p, q) for p, q in zip(x, y))
    return bool(np.array_equal(x, y))


@pytest.mark.parametrize("task", TASKS)
def test_generator_is_deterministic(task):
    gen = _load_gen(task)
    assert _same(gen.make_seed(3, 4), gen.make_seed(3, 4))
    assert not _same(gen.make_seed(3, 4), gen.make_seed(4, 4))


@pytest.mark.parametrize("task", TASKS)
def test_broken_submissions_score_zero(task, tmp_path):
    crash = tmp_path / "crash.py"
    crash.write_text("raise SystemExit(1)\n")
    assert _grade(task, crash, "1")["reward"] == 0
    silent = tmp_path / "silent.py"
    silent.write_text("pass\n")
    v = _grade(task, silent, "1")
    assert v["reward"] == 0 and v["codes"]


@pytest.mark.slow
@pytest.mark.parametrize("task", TASKS)
def test_reference_passes_dev_seeds(task):
    ref = ROOT / "tasks" / task / "solution" / _artifact(task)
    seeds = (ROOT / "tasks" / task / "tests/dev_seeds.txt").read_text()
    v = _grade(task, ref, seeds)
    assert v["reward"] == 1, v
