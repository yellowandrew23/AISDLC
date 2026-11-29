# Working rules

- Every change goes through a pull request from a branch; never commit to `main` directly.
- Write code with the `dev-style` skill, which applies `STYLE.md`. The PR reviewer scores every change against the same file (the slop meter) and blocks anything under the minimum score.
- PRs need a filled-in **Spec** and **Acceptance criteria**: the reviewer checks the diff against them. A PR without a spec will not auto-merge.
- Keep PRs small and single-purpose (under 300 changed lines) so they can auto-merge.
- Changes to `.github/`, `.claude/`, `CLAUDE.md` or `STYLE.md` never auto-merge; say so in the PR so the owner knows to review it.
- Run `python3 -m unittest discover -s tests -t .` before opening a PR, and `actionlint` after editing a workflow.
- Write scripts in Python (standard library only, Python 3.9+), not shell.
- New work starts as a GitHub issue in the spec format. Use the `write-spec` skill to write one.
