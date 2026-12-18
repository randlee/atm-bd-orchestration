"""The install doctor ignores roles/*.repo.md, the repo-owned role extensions atm-bd writes, and nothing else."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

cli = pytest.importorskip("atm_bd.cli", reason="the atm-bd framework is not installed; doctor not verified")
DOCTOR = Path(".claude/skills/atm-bd-orchestration/scripts/atm-hook-doctor.py")
ROLES = Path(".atm-bd/atm-bd-orchestration/roles")


@pytest.fixture
def installed(tmp_path, monkeypatch):
    monkeypatch.setattr("atm_bd.repo_config._prefix", lambda repo: "myp")
    policy = tmp_path / ".claude/project/quality-policy.md"
    policy.parent.mkdir(parents=True)
    policy.write_text("# Quality Policy\n", encoding="utf-8")
    assert cli.main(["install", "atm-bd-orchestration", "--repo", str(tmp_path)]) == 0
    return tmp_path


def doctor(repo: Path) -> tuple[int, str, str]:
    done = subprocess.run([sys.executable, "-I", str(repo / DOCTOR)], capture_output=True, text=True, check=False,
                          cwd=repo, timeout=120)
    return done.returncode, done.stdout.splitlines()[-1], done.stdout + done.stderr


def test_a_fresh_install_with_role_overlays_passes_the_doctor(installed):
    for role in (installed / ROLES).glob("*.md"):
        if not role.name.endswith(".repo.md"):
            role.with_name(role.name.removesuffix(".md") + ".repo.md").touch()  # the overlays, whichever atm-bd wrote
    (installed / ROLES / "architect.repo.md").write_text("repo extension\n", encoding="utf-8")
    code, last, output = doctor(installed)
    assert (code, last) == (0, "PASS"), output


def test_any_other_extra_role_file_still_fails_the_doctor(installed):
    (installed / ROLES / "stray.md").write_text("not installed\n", encoding="utf-8")
    code, last, output = doctor(installed)
    assert (code, last) == (1, "FAIL") and f"extra {(ROLES / 'stray.md').as_posix()}" in output, output
