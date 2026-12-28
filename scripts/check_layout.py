"""Check every task folder: required files exist and nothing secret reaches the agent image.

Run from anywhere:  python scripts/check_layout.py
Exit code 1 if any problem is found.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "instruction.md", "task.toml",
    "environment/Dockerfile", "environment/data/example_truth.json",
    "solution/solve.sh",
    "tests/Dockerfile", "tests/test.sh", "tests/dev_seeds.txt", "tests/gen.py", "tests/grade.py",
]
# What may sit in environment/: the Dockerfile and the example data. Nothing else.
ALLOWED_ENV = {"Dockerfile", "data"}
# Words that must never appear in files the agent can read.
LEAK = re.compile(r"private_seeds|grade\.py|gen\.py|solution/|reference\.py", re.I)


def problems(root: Path = ROOT) -> list[str]:
    out: list[str] = []
    tasks = sorted(p for p in (root / "tasks").iterdir() if p.is_dir())
    if not tasks:
        out.append("no tasks found")
    for t in tasks:
        for rel in REQUIRED:
            if not (t / rel).exists():
                out.append(f"{t.name}: missing {rel}")
        if not any(p.name != "example_truth.json" for p in (t / "environment/data").glob("*")):
            out.append(f"{t.name}: environment/data has no example input")
        env = t / "environment"
        if env.exists():
            extra = {p.name for p in env.iterdir()} - ALLOWED_ENV
            if extra:
                out.append(f"{t.name}: unexpected in environment/: {sorted(extra)}")
        for f in [t / "instruction.md", *(t / "environment").rglob("*")]:
            if f.is_file() and f.suffix in {".md", ".json", ".toml"} and LEAK.search(f.read_text(errors="ignore")):
                out.append(f"{t.name}: {f.relative_to(t)} mentions a hidden file")
        toml = (t / "task.toml")
        sh = (t / "solution/solve.sh")
        if toml.exists() and sh.exists():
            m = re.search(r'artifacts = \["(/app/[^"]+)"\]', toml.read_text())
            if not m or m.group(1) not in sh.read_text():
                out.append(f"{t.name}: task.toml artifact does not match solve.sh")
            if m and m.group(1) not in (t / "instruction.md").read_text():
                out.append(f"{t.name}: instruction.md does not name {m.group(1)}")
        if (t / "tests/private_seeds.txt").exists():
            # allowed on disk, but .gitignore must hide it
            if "private_seeds.txt" not in (root / ".gitignore").read_text():
                out.append("private_seeds.txt is not git-ignored")
    return out


if __name__ == "__main__":
    found = problems()
    print("\n".join(found) if found else "layout ok")
    sys.exit(1 if found else 0)
