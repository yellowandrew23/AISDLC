# AISDLC

A personal AI-assisted dev lifecycle: write a spec in the PR, let Claude build it, and have GitHub merge it automatically when tests pass and Claude's review clears your rules.

## How a PR flows

1. Open a PR whose description has a **Spec** and **Acceptance criteria** (the template prompts for them).
2. `.github/workflows/pr-pipeline.yml` runs three jobs:
   - **tests**: runs `TEST_COMMAND`.
   - **review**: Claude reads the spec and the diff and returns a verdict, a confidence score and its worst finding. It posts a summary comment and fails the job if the verdict is `fail`.
   - **merge**: if both passed, checks the rules and merges. If a rule isn't met, it comments why and leaves the PR for you.
3. The rules are in the `env:` block at the top of the workflow:

   | Rule | Default |
   |---|---|
   | `MIN_CONFIDENCE` | 0.8 |
   | `MAX_SEVERITY` | low |
   | `MAX_CHANGED_LINES` | 300 |
   | `PROTECTED_PATHS` | `.github/`, `.claude/`, `CLAUDE.md` never auto-merge |
   | `no-automerge` label | forces a manual merge |

## One-time setup (per GitHub account)

```sh
brew install gh && gh auth login
claude setup-token        # uses your Claude Pro plan; copy the token it prints
```

## Add it to a repo

1. Install the Claude GitHub App on the repo: https://github.com/apps/claude
2. `gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo <owner>/<repo>` (paste the token)
3. For any repo other than this one: `python3 scripts/install_into.py /path/to/repo`, then set `TEST_COMMAND` in its copy of the workflow.

Each review uses your Claude Pro usage, which is shared with your interactive Claude Code sessions.
