# Base image for every task's verifier.
# Same Python stack as the agent image, plus an unprivileged `sandbox` user.
# The grader runs as root and runs the submission as `sandbox`. Each task's tests/Dockerfile
# makes /tests unreadable to everyone but root, so the submission cannot read seeds or the generator.
# Build from the repository root:
#   docker build -f docker/grader-base.Dockerfile -t ghcr.io/mbote-droid/neurotermbench-grader-base:0.1.0 .
FROM python:3.12.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONHASHSEED=0 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1

COPY docker/agent-requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && rm /tmp/requirements.txt \
 && useradd --system --no-create-home --shell /usr/sbin/nologin sandbox

WORKDIR /app
