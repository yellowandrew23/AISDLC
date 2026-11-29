# AISDLC

A personal AI-assisted dev lifecycle. You describe a feature; an agent writes the spec as a GitHub issue, builds it, gets it reviewed for correctness **and style**, fixes what the review flags, and merges it when your rules pass. When it can't get there, it starts over once, then hands it to you.

## The loop

```
 you (phone, desktop, anywhere)
   │  "I want X"   Idea issue ──► spec agent (spec.yml) ─┐   or   write-spec skill / Agent task issue
   ▼                                                     ▼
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

### 1. Idea → spec → issue

Three ways in, all producing the same spec format:

- **Idea issue** (plain English, e.g. from your phone): the **Idea** template adds `agent-idea`. The spec agent (`.github/workflows/spec.yml`) reads the code, rewrites the issue into a spec by following the repo's `write-spec` skill (your words are kept at the bottom), and starts the build. Where your idea leaves something open, it picks the likely meaning and states the assumption in the spec.
- **write-spec skill** in a Claude Code session: it writes the spec with you and files it.
- **Agent task issue**: you write the spec yourself.

The `write-spec` skill (`.claude/skills/write-spec/`) is the one definition of a good spec: it turns a description into an issue with **Spec**, **Acceptance criteria** and **Out of scope**, sized to fit in one PR, and labels it `agent-ready`. The issue template (`.github/ISSUE_TEMPLATE/agent-task.md`) has the same shape and adds the label itself, for writing one by hand.

### 2. Build (`.github/workflows/build.yml`)

Starts when an issue gets `agent-ready`, which the **Agent task** issue template adds on submit, so opening an issue from that template (phone included) starts a build. Blank issues don't. Only labels added by someone with write access count, because the repo is public. Builds run one at a time. Claude only edits files and runs tests; the workflow commits, pushes, opens the PR, and starts the pipeline.

### 3. Review and gate (`.github/workflows/pr-pipeline.yml`, `.github/aisdlc/gate.py`)

- **tests** runs `TEST_COMMAND`.
- **review**: Claude grades the diff against the spec (verdict, worst finding, confidence) and against `STYLE.md` using the `style-review` skill: a **style score** from 0 to 10 plus the **slop** it found. Agents write code with the `dev-style` skill, which applies the same `STYLE.md`, so writing and reviewing can't drift apart.
- **gate** turns those into one decision:

| Decision | When |
|---|---|
| **merge** | tests pass, spec met, worst finding ≤ `MAX_SEVERITY`, style ≥ `MIN_STYLE_SCORE`, confidence ≥ `MIN_CONFIDENCE`, ≤ `MAX_CHANGED_LINES`, no protected paths, no `no-automerge` label |
| **fix** | something code can fix failed (tests, spec, bugs, style) **and** it's an agent PR |
| **human** | a rule only you can clear, your own PR failed (the agent never pushes to your branches) |

Anything that breaks along the way (a crashed review, a failed push) fails the run with a red X and GitHub's failure email. There are no quiet second paths.

### 4. Fix loop and fresh start

A **fix** sends the review's findings to Claude, which fixes them on the same branch, and the pipeline runs again. The re-review is anchored to the last one: it checks that the flagged problems were fixed and looks for new slop only in the lines changed since. Without that, a fresh reviewer finds a different nit each round and the loop never converges (seen on jev-command-guard#11: 8/10 four times, with the advice flip-flopping). After `MAX_FIX_ATTEMPTS` (3) fixes, it stops patching: the PR is closed and its branch deleted, and the issue is rebuilt **from a fresh branch**. The new attempt is told what sank the last one. After `MAX_RESTARTS` (1) rebuilds, the issue gets `needs-human`.

Worst case per issue: 2 builds × (1 review + 3 fixes) ≈ 16 Claude runs on your plan, then it stops.

## Rules

All in the `env:` block at the top of `pr-pipeline.yml`: `TEST_COMMAND`, `MIN_CONFIDENCE`, `MAX_SEVERITY`, `MIN_STYLE_SCORE`, `MAX_CHANGED_LINES`, `PROTECTED_PATHS`, `MERGE_METHOD`, `MAX_FIX_ATTEMPTS`, `MAX_RESTARTS`. `build.yml` has its own `TEST_COMMAND`.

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
```

and install the Claude GitHub App on it (https://github.com/apps/claude). Re-running `install_into.py` updates the pipeline but keeps the repo's own `env:` values and its `STYLE.md`.

To use `write-spec` from any Claude Code session on your machine, link it into your user skills:

```sh
ln -s ~/Documents/AISDLC/.claude/skills/write-spec ~/.claude/skills/write-spec
```

