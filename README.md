# NeuroTermBench

[![ci](https://github.com/mbote-droid/neurotermbench/actions/workflows/ci.yml/badge.svg)](https://github.com/mbote-droid/neurotermbench/actions/workflows/ci.yml)
[![images](https://github.com/mbote-droid/neurotermbench/actions/workflows/images.yml/badge.svg)](https://github.com/mbote-droid/neurotermbench/actions/workflows/images.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)
![tasks](https://img.shields.io/badge/tasks-6-informational.svg)

Terminal tasks in computational neuroscience, for testing AI agents. Each task has a hidden data generator, an expert reference solution and a grader. The graders check the method, not only the answer.

Six tasks so far. More are planned (see Status).

| task | what the agent must do | the trap |
|---|---|---|
| `t01-two-timescale-intervals` | fit two decay times to noisy traces and give honest 95% intervals | some traces cannot separate the two times, and curve-fit error bars are too narrow on the rest |
| `t02-mutual-information-bias` | estimate stimulus-response information from few trials | the plug-in estimate invents bits, and the textbook fixes are still biased |
| `t03-pseudoreplication` | estimate a condition effect from neurons nested in animals | neurons from one animal are not independent, and the popular fixes miss the design |
| `t04-eeg-file-forensics` | recover what a raw EEG file's header got wrong, then measure the P300 | the header lies about the sampling rate and scale, and the layout, polarity and stimulus delay are only in the data |
| `t05-spike-synchrony-at-scale` | find neuron pairs that fire together on a ms scale among about 1M spikes | shared slow rate changes fake synchrony, 276 pairs need FDR control, and building all pairwise spike differences needs about 16 GB |
| `t06-hodgkin-huxley-solver-traps` | simulate Hodgkin-Huxley membranes and report spike times to 0.05 ms | short pulses get stepped over, the rates are 0/0 at two potentials, the temperature factor touches only the rates, nA must become uA/cm2 |

## How a task works

The agent gets `instruction.md` and a small example file in `/app/data`, and writes one script. The grader runs that script on new hidden cases and gives a reward of 1 or 0. The agent never sees the generator, the grader, the reference solution or the seeds.

```
tasks/<task>/
  instruction.md      what the agent reads
  task.toml           metadata, the file to collect
  environment/        agent image: Dockerfile and example data only
  solution/           reference solution (never in the agent image)
  tests/              generator, grader, seeds (verifier image only)
```

See `docs/DESIGN.md` for the isolation and `docs/LESSONS.md` for what building each task taught.

## Checking the graders

A grader is only worth trusting if it is tested. For each task, `validation/` runs the reference, at least one different valid method, and planted-bug methods. The valid ones must score 1 and every planted bug must score 0.

```
make validate     # writes docs/VALIDATION_REPORT.md
make test         # layout, generators, every reference on its dev seeds
```

## Run it

```
make setup
make test-fast
python agent_eval/harness.py --help     # quick agent runs without Docker
```

For scores you report, run the tasks with Harbor so the agent has no network and its own kernel namespace:

```
harbor run -p tasks/t01-two-timescale-intervals -a claude-code -m <model>
```

Make hidden seeds with `make seeds` and copy them into the verifier build. Without them the grader uses the public dev seeds.

## Status

Done: four tasks, their graders, planted-bug validation, unit tests, base images written.

Not done yet:
- The Docker images have not been built or run here.
- No AI model has been run on these tasks, so how hard they are for models is not measured.
- `uv.lock` is not generated, and the base images pin versions without hashes.
- More tasks: a speed and memory limit task, a solver stability task, a buggy-code task.

## License

MIT. See `LICENSE`.
