# Security

Please do not open a public issue for a security problem. Use GitHub's private vulnerability reporting for this repository, or email the maintainer address listed in `CITATION.cff`. Reports are answered within a week.

## Scope

The graders run code written by an agent. Grade untrusted code only inside the Harbor containers, or as root with the `sandbox` user, never as a normal user account. Reports about reading hidden seeds, the generator or the reference answers from a submission, escaping the sandbox user, or tampering with a verdict are in scope. The harness in `agent_eval/` is a development tool and does not turn the network off.