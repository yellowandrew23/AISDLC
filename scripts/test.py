#!/usr/bin/env python3
"""Tests for this repo: check the Python scripts and lint the GitHub workflows."""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(cmd):
    print("$", " ".join(cmd))
    return subprocess.run(cmd, cwd=ROOT).returncode == 0


def check_python():
    print("== python scripts ==")
    ok = True
    for path in sorted([*(ROOT / "scripts").glob("*.py"), *(ROOT / ".github/aisdlc").glob("*.py")]):
        try:
            compile(path.read_text(), str(path), "exec")
            print(f"ok  {path.relative_to(ROOT)}")
        except SyntaxError as e:
            print(f"FAIL {path.relative_to(ROOT)}: {e}")
            ok = False
    if shutil.which("ruff"):
        ok = run(["ruff", "check", "scripts"]) and ok
    else:
        print("ruff not installed; skipping lint (brew install ruff)")
    return ok


def check_workflows():
    print("== actionlint ==")
    if shutil.which("actionlint"):
        return run(["actionlint"])
    if shutil.which("docker"):
        # GitHub's ubuntu runners have docker, so CI always runs this.
        return run(["docker", "run", "--rm", "-v", f"{ROOT}:/repo", "-w", "/repo", "rhysd/actionlint:latest"])
    print("actionlint not installed; skipping (brew install actionlint)")
    return True


def unit_tests():
    print("== unit tests ==")
    return run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."])


def main():
    results = [check_python(), unit_tests(), check_workflows()]
    if all(results):
        print("All checks passed.")
        return 0
    print("Some checks failed.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
