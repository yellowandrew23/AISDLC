#!/usr/bin/env python3
"""Port the AISDLC PR pipeline into another repo.

Usage: python3 scripts/install_into.py /path/to/other-repo
"""
import argparse
import shutil
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
WORKFLOW = Path(".github/workflows/pr-pipeline.yml")
PR_TEMPLATE = Path(".github/pull_request_template.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", type=Path, help="path to the repo to install into")
    dest = parser.parse_args().repo.expanduser().resolve()

    if not (dest / ".git").exists():
        print(f"{dest} is not a git repo", file=sys.stderr)
        return 1

    (dest / WORKFLOW).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC / WORKFLOW, dest / WORKFLOW)
    print(f"copied  {WORKFLOW}")

    if (dest / PR_TEMPLATE).exists():
        print(f"kept    {PR_TEMPLATE} (already exists; add a Spec section if it has none)")
    else:
        shutil.copy2(SRC / PR_TEMPLATE, dest / PR_TEMPLATE)
        print(f"copied  {PR_TEMPLATE}")

    print(f"""
Installed into {dest}.

Next:
  1. Edit TEST_COMMAND (and the other rules) in {dest / WORKFLOW}
  2. Install the Claude GitHub App on that repo: https://github.com/apps/claude
  3. Add the secret:  gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo <owner>/<repo>
  4. Commit and push, then open a PR with a Spec section to try it.""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
