#!/usr/bin/env python3
"""Create a git-initialized FAIR research project from this template.

Non-interactive generator used by Devboard Quick Start. Copies the template's
committed files (never local data, results or logs) into a target that does not
yet exist, fills in the project name, initializes Git, and can create a private
GitHub repository. The assay is chosen later by the agent-run project interview.

  create_project.py ../01_active/my-study --slug my-study --name "My study"
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

# Template-only files that a generated project must not carry.
EXCLUDED = {"scripts/create_project.py", "tests/test_create_project.py"}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("target", type=Path, help="new project directory; must not exist")
    p.add_argument("--slug", required=True, help="lowercase slug, e.g. clip-pilot")
    p.add_argument("--name", required=True, help="display name, e.g. CLIP pilot study")
    p.add_argument("--github", help="GitHub OWNER/REPOSITORY to create and push to")
    p.add_argument("--visibility", choices=("private", "public"), default="private")
    # Accepted for Devboard's generator contract; this template has no such steps.
    for flag in ("--skip-sync", "--skip-beads", "--skip-index"):
        p.add_argument(flag, action="store_true", help="accepted for compatibility; no-op")
    return p.parse_args()


def validate(slug: str, github: str | None) -> None:
    if not re.fullmatch(r"[a-z][a-z0-9-]*", slug):
        raise ValueError(
            "--slug must start with a lowercase letter and contain only lowercase letters, digits, and hyphens"
        )
    if github and not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", github):
        raise ValueError("--github must use OWNER/REPOSITORY form")


def copy_template(source: Path, target: Path) -> None:
    """Extract the template's committed HEAD into target (git archive), so
    untracked raw data, results and agent logs never leak into a new project."""
    archive = subprocess.run(
        ["git", "archive", "--format=tar", "HEAD"],
        cwd=source,
        check=True,
        capture_output=True,
    ).stdout
    target.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter="tar")
    for rel in EXCLUDED:
        (target / rel).unlink(missing_ok=True)


def fill_identity(target: Path, name: str, github: str | None) -> None:
    # json.dumps gives a double-quoted string that is valid YAML and CFF.
    quoted = json.dumps(name)
    profile = target / "project.yaml"
    profile.write_text(profile.read_text().replace("  name: null", f"  name: {quoted}", 1))
    cff = target / "CITATION.cff"
    text = cff.read_text().replace('title: "<PROJECT_NAME>"', f"title: {quoted}")
    if github:
        text = text.replace("https://github.com/<org>/<repo>", f"https://github.com/{github}")
    cff.write_text(text)


def initialize_git(target: Path) -> None:
    env = os.environ | {
        "GIT_AUTHOR_NAME": "Template Bootstrap",
        "GIT_AUTHOR_EMAIL": "template-bootstrap@localhost",
        "GIT_COMMITTER_NAME": "Template Bootstrap",
        "GIT_COMMITTER_EMAIL": "template-bootstrap@localhost",
    }
    for cmd in (
        ["git", "init", "-q", "-b", "main"],
        ["git", "add", "-A"],
        ["git", "commit", "-q", "-m", "Initial template bootstrap"],
    ):
        subprocess.run(cmd, cwd=target, check=True, env=env)


def create_github_repository(target: Path, repository: str, visibility: str) -> None:
    if shutil.which("gh") is None:
        raise RuntimeError("GitHub CLI is required for --github; install and authenticate `gh`.")
    subprocess.run(
        [
            "gh",
            "repo",
            "create",
            repository,
            f"--{visibility}",
            "--source",
            str(target),
            "--remote",
            "origin",
            "--push",
        ],
        cwd=target,
        check=True,
    )


def main() -> int:
    args = parse_args()
    validate(args.slug, args.github)
    source = Path(__file__).resolve().parents[1]
    target = args.target.resolve()
    if target.exists():
        raise ValueError(f"target already exists: {target}")

    copy_template(source, target)
    fill_identity(target, args.name, args.github)
    initialize_git(target)
    if args.github:
        create_github_repository(target, args.github, args.visibility)

    print(f"Created {args.name} at {target}")
    print(
        f"Next: cd {target} && bash scripts/setup.sh, then start your coding agent and say "
        '"I\'m starting a new project."'
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2) from error
