# Design

## What the agent can see

The agent image is built from `environment/`: a Dockerfile and `data/` with one example file and its true answers. Nothing else. `scripts/check_layout.py` fails if anything else is there, or if a readable file mentions the grader, the generator or the seeds.

## What the verifier does

`tests/` is copied into a separate verifier image and made unreadable to everyone but root. `test.sh` runs as root, copies in the agent's one output file, and `grade.py` runs it as the unprivileged `sandbox` user inside an empty temp folder with a stripped environment and a time limit. The submission cannot read `/tests`, so it cannot read seeds, the generator or the reference.

If `private_seeds.txt` is present it is used. Otherwise `dev_seeds.txt`. The reward file starts at 0 and is overwritten only when grading finishes, so a crash gives 0.

## How a grader is judged

A grader is accepted when, over several independent batches of cases:

- the reference solution scores 1 every time,
- a different valid method also scores 1 every time,
- every planted-bug method scores 0.

All cases from all seeds are pooled before judging. The pooled count is large enough that the reference does not fail by chance.

## Reward

One number, 0 or 1. The grader also writes `verdict.json` with named failure codes and the measured statistics, so a failure says which check caught it.

## What is not controlled here

The Docker images and the no-network setting come from the Harbor run, not from this repository's tests. `agent_eval/harness.py` runs no Docker and leaves the network on, so use it only to iterate.
