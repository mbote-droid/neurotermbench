#!/usr/bin/env bash
# Verifier entry point. Runs as root in a fresh verifier container; the agent's
# /app/estimate_information.py is copied in as an artifact. The submission itself runs as
# the unprivileged `sandbox` user, which cannot read /tests (seeds, generator, grader).
set -euo pipefail

readonly SUBMISSION="/app/estimate_information.py"
readonly REWARD_DIR="/logs/verifier"

seeds="/tests/dev_seeds.txt"
if [[ -s /tests/private_seeds.txt ]]; then
  seeds="/tests/private_seeds.txt"
fi

mkdir -p "${REWARD_DIR}"
echo 0 > "${REWARD_DIR}/reward.txt"  # fail closed if anything below crashes

if [[ ! -f "${SUBMISSION}" ]]; then
  echo "no submission at ${SUBMISSION}" >&2
  exit 0
fi

python3 /tests/grade.py --submission "${SUBMISSION}" --seeds "${seeds}" --reward-dir "${REWARD_DIR}" || true
