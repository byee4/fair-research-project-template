"""The Devboard Quick Start generator: creates a clean, committed project and honors its contract."""

import shutil
import subprocess
import sys

import pytest
import yaml
from conftest import ROOT

IGNORE = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", ".ruff_cache")
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


@pytest.fixture
def template(tmp_path, monkeypatch):
    """A committed copy of the working tree, plus an untracked raw-data file."""
    for k, v in GIT_ENV.items():
        monkeypatch.setenv(k, v)
    src = tmp_path / "template"
    shutil.copytree(ROOT, src, ignore=IGNORE, symlinks=True)
    subprocess.run(["git", "init", "-q"], cwd=src, check=True)
    subprocess.run(["git", "add", "-A"], cwd=src, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "t"], cwd=src, check=True)
    (src / "data/raw/secret.fastq").write_text("@r\nACGT\n")
    return src


def create(template, target, *extra):
    return subprocess.run(
        [sys.executable, template / "scripts/create_project.py", target, *extra],
        capture_output=True,
        text=True,
    )


def test_creates_committed_project(template, tmp_path):
    target = tmp_path / "out" / "my-study"
    # No --github here: that would call the real `gh repo create`.
    r = create(template, target, "--slug", "my-study", "--name", 'Pilot: "CLIP"', "--skip-sync", "--skip-beads")
    assert r.returncode == 0, r.stderr
    assert "Created" in r.stdout
    assert yaml.safe_load((target / "project.yaml").read_text())["project"]["name"] == 'Pilot: "CLIP"'
    assert yaml.safe_load((target / "CITATION.cff").read_text())["title"] == 'Pilot: "CLIP"'
    assert not (target / "scripts/create_project.py").exists()
    assert not (target / "tests/test_create_project.py").exists()
    assert not (target / "data/raw/secret.fastq").exists()
    status = subprocess.run(["git", "status", "--porcelain"], cwd=target, capture_output=True, text=True)
    assert status.stdout == ""


def test_github_sets_citation_repository(tmp_path):
    from create_project import fill_identity

    for f in ("project.yaml", "CITATION.cff"):
        shutil.copy(ROOT / f, tmp_path / f)
    fill_identity(tmp_path, "x", "lab/my-study")
    assert (
        yaml.safe_load((tmp_path / "CITATION.cff").read_text())["repository-code"] == "https://github.com/lab/my-study"
    )


def test_refuses_existing_target(template, tmp_path):
    target = tmp_path / "exists"
    target.mkdir()
    r = create(template, target, "--slug", "ok", "--name", "x")
    assert r.returncode == 2
    assert "already exists" in r.stderr


def test_rejects_bad_slug(template, tmp_path):
    r = create(template, tmp_path / "new", "--slug", "Bad_Slug", "--name", "x")
    assert r.returncode == 2
    assert "--slug" in r.stderr
    assert not (tmp_path / "new").exists()
