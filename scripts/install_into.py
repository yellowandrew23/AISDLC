#!/usr/bin/env python3
"""Install or update the AISDLC pipeline in another repo.

Usage: python3 scripts/install_into.py /path/to/repo [--github OWNER/REPO]

Pipeline files are overwritten with the latest versions, but the values in each workflow's env block
(TEST_COMMAND, thresholds, protected paths...) are kept from the repo's existing copy. Files a repo
customises (STYLE.md, templates) are only added if missing. With --github it also creates the labels
and lets workflows open PRs.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
PIPELINE = [  # always updated
    ".github/workflows/pr-pipeline.yml",
    ".github/workflows/build.yml",
    ".github/workflows/spec.yml",
    ".github/aisdlc/gate.py",
    ".claude/skills/style-review/SKILL.md",
    ".claude/skills/dev-style/SKILL.md",
    ".claude/skills/write-spec/SKILL.md",
]
CUSTOMISABLE = [  # only added if missing
    "STYLE.md",
    ".github/pull_request_template.md",
    ".github/ISSUE_TEMPLATE/agent-task.md",
    ".github/ISSUE_TEMPLATE/idea.md",
]
LABELS = {
    "agent-idea": ("c5def5", "Plain-English idea: the spec agent turns it into a spec"),
    "agent-ready": ("0e8a16", "Spec is ready: the build agent picks this up"),
    "agent-working": ("fbca04", "The build agent is working on this"),
    "agent": ("5319e7", "PR built by the AISDLC agent"),
    "needs-human": ("d93f0b", "The agent gave up or a rule needs a person"),
    "no-automerge": ("b60205", "Never auto-merge this PR"),
}
ENV_LINE = re.compile(r"^  ([A-Z_]+):")


def env_block(lines):
    """Map each key in the top-level env: block to its full line."""
    values, inside = {}, False
    for line in lines:
        if line.rstrip() == "env:":
            inside = True
        elif inside and line and not line.startswith(" "):
            break
        elif inside and ENV_LINE.match(line):
            values[ENV_LINE.match(line).group(1)] = line
    return values


def merge_env(new_text: str, old_text: str) -> str:
    """The new workflow, with env values the repo already set carried over."""
    kept = env_block(old_text.splitlines())
    lines = new_text.splitlines()
    for key, line in env_block(lines).items():
        if key in kept:
            lines[lines.index(line)] = kept[key]
    return "\n".join(lines) + "\n"


def install_files(dest: Path) -> None:
    for rel in PIPELINE:
        src, target = SRC / rel, dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        text = src.read_text()
        if rel.endswith(".yml") and target.exists():
            text = merge_env(text, target.read_text())
        target.write_text(text)
        print(f"updated {rel}")
    for rel in CUSTOMISABLE:
        target = dest / rel
        if target.exists():
            print(f"kept    {rel}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SRC / rel, target)
        print(f"added   {rel}")


def setup_github(repo: str) -> None:
    for name, (color, description) in LABELS.items():
        subprocess.run(["gh", "label", "create", name, "--repo", repo, "--color", color,
                        "--description", description, "--force"], check=True, capture_output=True)
    print(f"labels  {', '.join(LABELS)}")
    # The build job opens PRs with the workflow token, which GitHub blocks unless this is on.
    subprocess.run(["gh", "api", "-X", "PUT", f"repos/{repo}/actions/permissions/workflow",
                    "-f", "default_workflow_permissions=read", "-F", "can_approve_pull_request_reviews=true"],
                   check=True, capture_output=True)
    print("setting workflows may open pull requests")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", type=Path, help="path to the repo to install into")
    parser.add_argument("--github", metavar="OWNER/REPO", help="also create labels and repo settings on GitHub")
    args = parser.parse_args()
    dest = args.repo.expanduser().resolve()

    if not (dest / ".git").exists():
        print(f"{dest} is not a git repo", file=sys.stderr)
        return 1
    if dest != SRC:
        install_files(dest)
    if args.github:
        setup_github(args.github)

    print(f"""
Next, in {dest}:
  1. Check TEST_COMMAND and the rules in .github/workflows/pr-pipeline.yml and build.yml
  2. Edit STYLE.md to match how you write code
  3. Commit on a branch and open a PR (it touches .github/, so you merge it yourself)
  4. Needs the Claude GitHub App and the CLAUDE_CODE_OAUTH_TOKEN secret on the repo""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
