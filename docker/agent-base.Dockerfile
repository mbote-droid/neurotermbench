# Base image for every task's agent environment.
# Python and the pinned numerical stack only. No grader, no generator.
# Build from the repository root:
#   docker build -f docker/agent-base.Dockerfile -t ghcr.io/mbote-droid/neurotermbench-agent-base:0.1.0 .
FROM python:3.12.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONHASHSEED=0 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1

COPY docker/agent-requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && rm /tmp/requirements.txt

WORKDIR /app
