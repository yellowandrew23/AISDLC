# AISDLC

A personal AI-assisted dev lifecycle. You describe a feature; an agent writes the spec as a GitHub issue, builds it, gets it reviewed for correctness **and style**, fixes what the review flags, and merges it when your rules pass. When it can't get there, it starts over once, then hands it to you.

## The loop

```
 you (phone, desktop, anywhere)
   │  "I want X"            write-spec skill
   ▼
 GitHub issue with a Spec ──► label agent-ready
   │                                        build.yml
   ▼
 build agent: fresh branch from main, implements + tests, opens PR (label: agent)
   │                                        pr-pipeline.yml
   ▼
 tests ─┐
        ├──► gate ──► merge ─────────────────────────────► issue closes
 review ┘     │
 (spec, bugs, ├──► fix: same branch, up to 3 attempts ──► back to tests + review
  slop meter) │        └─ still failing? close PR, delete branch,
              │           rebuild from scratch (once) ──► back to the build agent
              └──► human: comment why, label needs-human
```

### 1. Spec → issue

The `write-spec` skill (`.claude/skills/write-spec/`) turns a description into an issue with **Spec**, **Acceptance criteria** and **Out of scope**, sized to fit in one PR, and labels it `agent-ready`. The issue template (`.github/ISSUE_TEMPLATE/agent-task.md`) has the same shape if you write one by hand.

### 2. Build (`.github/workflows/build.yml`)

Starts when an issue gets `agent-ready` (event-driven, so it's instant). An hourly sweep also picks up anything missed, and you can start it by hand from the Actions tab. Builds run one at a time. Claude only edits files and runs tests; the workflow commits, pushes, opens the PR, and starts the pipeline.

### 3. Review and gate (`.github/workflows/pr-pipeline.yml`, `.github/aisdlc/gate.py`)

- **tests** runs `TEST_COMMAND`.
- **review**: Claude grades the diff against the spec (verdict, worst finding, confidence) and against `STYLE.md` using the `style-review` skill: a **style score** from 0 to 10 plus the **slop** it found.
- **gate** turns those into one decision:

| Decision | When |
|---|---|
| **merge** | tests pass, spec met, worst finding ≤ `MAX_SEVERITY`, style ≥ `MIN_STYLE_SCORE`, confidence ≥ `MIN_CONFIDENCE`, ≤ `MAX_CHANGED_LINES`, no protected paths, no `no-automerge` label, **and then** Jev's p(safe to merge without a human) ≥ `JEV_MERGE_MIN` |
| **fix** | something code can fix failed (tests, spec, bugs, style) **and** it's an agent PR |
| **human** | everything else: a rule only you can clear, no review result, your own PR failed (the agent never pushes to your branches), or Jev unsure or unavailable |

### Jev: the last word on merges

Claude's `confidence` is Claude rating itself, so "0.8" doesn't mean it's right 80% of the time. So when every other rule has passed, the gate asks [Jev](https://docs.typesafe.ai) one calibrated yes/no question (`.github/aisdlc/jev.py`): *is this safe to merge without a human?* The PR's facts go in as data: the review's verdict, findings and scores, changed lines and file paths. Below `JEV_MERGE_MIN` (0.7, TypeSafe's suggested "yes" band), or if Jev errors or has no key, the PR goes to you instead. It costs one cheap call per mergeable PR.

The 0.7 threshold is a starting point, not a calibration: on two hand-made PRs, Jev gave a small tested eval change 0.79 and an auth change with a destructive migration 0.10. Tune it against real PRs.

### 4. Fix loop and fresh start

A **fix** sends the review's findings to Claude, which fixes them on the same branch, and the pipeline runs again. After `MAX_FIX_ATTEMPTS` (3) fixes, it stops patching: the PR is closed and its branch deleted, and the issue is rebuilt **from a fresh branch**. The new attempt is told what sank the last one. After `MAX_RESTARTS` (1) rebuilds, the issue gets `needs-human`.

Worst case per issue: 2 builds × (1 review + 3 fixes) ≈ 16 Claude runs on your plan, then it stops.

## Rules

All in the `env:` block at the top of `pr-pipeline.yml`: `TEST_COMMAND`, `MIN_CONFIDENCE`, `MAX_SEVERITY`, `MIN_STYLE_SCORE`, `MAX_CHANGED_LINES`, `PROTECTED_PATHS`, `MERGE_METHOD`, `MAX_FIX_ATTEMPTS`, `MAX_RESTARTS`, `JEV_MERGE_MIN`, `JEV_PROVIDER`, `JEV_MODEL`. `build.yml` has its own `TEST_COMMAND`.

## Safety

- Agents never change `.github/` or `.claude/`. The workflow strips those from their commits, and its token can't push workflow files anyway.
- The gate's code is always taken from `main`, so a PR can't loosen its own gate. The Claude action also refuses to run on a PR that changes its workflow.
- PRs from forks get tests only: no Claude, no fixes, no merge.
- Only people with triage/write access can add labels, so only you can send work to the agent.
- `merge` uses `--match-head-commit`, so only the exact commit that was reviewed gets merged.

## Setup

```sh
brew install gh && gh auth login
claude setup-token                       # with your Claude plan; copy the token
```

For each repo:

```sh
python3 scripts/install_into.py /path/to/repo --github OWNER/REPO   # files + labels + repo setting
gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo OWNER/REPO               # paste the token
gh secret set OPENROUTER_API_KEY --repo OWNER/REPO                    # for the Jev veto (or set JEV_MERGE_MIN to "")
```

and install the Claude GitHub App on it (https://github.com/apps/claude). Re-running `install_into.py` updates the pipeline but keeps the repo's own `env:` values and its `STYLE.md`.

To use `write-spec` from any Claude Code session on your machine, link it into your user skills:

```sh
ln -s ~/Documents/AISDLC/.claude/skills/write-spec ~/.claude/skills/write-spec
```

Scheduled workflows in public repos are paused by GitHub after 60 days with no commits.
