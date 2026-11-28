# Working rules

- Every change goes through a pull request from a branch; never commit to `main` directly.
- Fill in the PR template: the **Spec** and **Acceptance criteria** are what the review gate checks the diff against. A PR without a spec will not auto-merge.
- Keep PRs small and single-purpose (under 300 changed lines) so they can auto-merge.
- Changes to `.github/`, `.claude/` or this file never auto-merge; say so in the PR so the owner knows to review it.
- Run `python3 scripts/test.py` before opening a PR.
- Write scripts in Python (standard library only, Python 3.9+), not shell.
