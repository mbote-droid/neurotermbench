# Verifier image for t06-hodgkin-huxley-solver-traps (Harbor builds this from the tests/ directory).
# The grader base image provides Python with the pinned stack and an unprivileged `sandbox` user.
FROM ghcr.io/mbote-droid/neurotermbench-grader-base:0.1.0

COPY . /tests/
RUN chmod -R go-rwx /tests && chmod 0700 /tests/test.sh

# Private evaluation seeds can be copied over /tests/private_seeds.txt before the build;
# without them the public dev split is used and the score is not held out.
