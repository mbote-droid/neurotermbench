# Release checklist

Steps that need Docker, a network or API keys. Do them in order on your own computer. Tick each one when it works.

## 1. Build and test the images

- [ ] `make images` builds the agent and grader base images.
- [ ] For each task, build both images (shown for t01, repeat for t02 and t03):
  - `docker build -t t01-agent tasks/t01-two-timescale-intervals/environment`
  - `docker build -t t01-verifier tasks/t01-two-timescale-intervals/tests`
- [ ] The reference solution must score 1 inside the verifier:
  - `mkdir -p /tmp/out`
  - `docker run --rm -v "$PWD/tasks/t01-two-timescale-intervals/solution/fit_timeconstants.py:/app/fit_timeconstants.py:ro" -v /tmp/out:/logs/verifier t01-verifier bash /tests/test.sh`
  - `cat /tmp/out/reward.txt` shows `1`.
- [ ] An empty script (`pass`) must score 0.
- [ ] A script that tries to read `/tests/gen.py` or `/tests/dev_seeds.txt` must fail and score 0. This proves the agent's code cannot see the generator or the seeds.
- [ ] The agent image holds only `/app/data`. Check with `docker run --rm t01-agent ls -R /app`.

## 2. Publish the images

- [ ] Push a tag: `git tag v0.1.0 && git push origin v0.1.0`. The `images` workflow pushes both base images.
- [ ] Make the two packages public on GitHub (Packages settings), or Harbor cannot pull them.
- [ ] Make hidden seeds with `make seeds`. Keep them out of GitHub. Copy each `private_seeds.txt` into its `tests/` folder before building the verifier image you use for real scores.

## 3. Run the tasks with Harbor

- [ ] Install Harbor from its own instructions.
- [ ] Oracle run for each task. It must score 1: `harbor run -p tasks/t01-two-timescale-intervals -a oracle`
- [ ] Run real models, about 5 attempts per task per model: `harbor run -p tasks/t01-two-timescale-intervals -a claude-code -m <model>`
- [ ] For quick tries without Docker, use `python agent_eval/harness.py --help`. Do not report those scores.
- [ ] Read every failed attempt. Mark it hard (the model made a real mistake) or unfair (the task or grader was wrong). Fix unfair ones and revalidate with `make validate`.
- [ ] Write the pass rates and the failure notes in `docs/RESULTS.md`.

## 4. Lock the dependencies

- [ ] `uv lock`, commit `uv.lock`.
- [ ] Change `uv sync` to `uv sync --frozen` in `Makefile` and `.github/workflows/ci.yml`.
- [ ] `uv export --no-dev --format requirements-txt -o docker/agent-requirements.txt` to add hashes.
- [ ] Add `--require-hashes` to the `pip install` line in both files in `docker/`.
- [ ] Rebuild the images and rerun step 1.

## 5. Optional

- [ ] `mkdocs.yml` and a docs website.
- [ ] Rewrite `README.md`, `docs/` and the three `instruction.md` files in your own words.
