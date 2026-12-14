"""atm-hook-doctor.py against copied install folders with controlled file contents.

Every run is a real `python3 -I atm-hook-doctor.py` process; the record is the
`.atm-bd/installed.toml` table `atm-bd install` writes.
"""
from __future__ import annotations

import ast
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "atm-hook-doctor.py"
REQUEST = {"schema_version": "1.0.0", "hook": "doctor", "team": "my-team", "phase": "bj", "custom": {}}
TIMEOUT = 120
PY = Path(sys.executable)
FIX = "atm-bd install atm-bd-orchestration"
SKILL_FILES = {
    ".claude/skills/atm-bd-orchestration/SKILL.md": "# orchestration\nteam: my-team\n",
    ".claude/skills/atm-bd-orchestration/scripts/tool.py": "print('tool')\n",
    ".claude/skills/atm-beads/SKILL.md": "# beads\n",
    ".claude/agents/dev-sanity.md": "---\nname: dev-sanity\n---\n",
    ".atm-bd/atm-bd-orchestration/templates/dev-template.xml.j2": "<task/>\n",
    ".atm-bd/atm-bd-orchestration/roles/sanity.md": "# sanity\n",
    ".atm-bd/atm-bd-orchestration/formulas/README.md": "# formulas\n",
}


def _run(argv, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run([str(a) for a in argv], capture_output=True, text=True, timeout=TIMEOUT, check=False, **kwargs)


def _record(repo: Path, paths: list[str]) -> str:
    rows = "\n".join(f'"{p}" = "{hashlib.sha256((repo / p).read_bytes()).hexdigest()}"' for p in sorted(paths))
    return (f'[atm-bd]\nversion = "0.25.0"\n\n[atm-bd.plugins.atm-bd-orchestration]\nfiles = []\n\n'
            f'[atm-bd.plugins.atm-bd-orchestration.sha256]\n{rows}\n')


@pytest.fixture
def install(tmp_path: Path) -> Path:
    """A copied install folder: <repo>/.claude with skill files, the doctor at its installed path, and the record."""
    repo = tmp_path / "repo"
    for rel, text in SKILL_FILES.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    doctor = repo / ".claude/skills/atm-bd-orchestration/scripts/atm-hook-doctor.py"
    shutil.copy2(SCRIPT, doctor)
    (repo / ".atm-bd").mkdir(exist_ok=True)  # the installed templates, formulas and roles live under it
    (repo / ".atm-bd/installed.toml").write_text(_record(repo, [*SKILL_FILES, doctor.relative_to(repo).as_posix()]),
                                                 encoding="utf-8")
    # Byte-compiled caches are not shipped files and never count as extra.
    cache = repo / ".claude/skills/atm-beads/__pycache__/x.cpython-311.pyc"
    cache.parent.mkdir()
    cache.write_bytes(b"\x00")
    return repo / ".claude"


def doctor_cli(python: Path, dest: Path, *flags: str) -> subprocess.CompletedProcess:
    return _run([python, "-I", dest / "skills/atm-bd-orchestration/scripts/atm-hook-doctor.py", *flags], cwd=dest.parent)


def doctor_hook(python: Path, dest: Path, *flags: str, request: dict = REQUEST) -> subprocess.CompletedProcess:
    return _run([python, "-I", *flags, dest / "skills/atm-bd-orchestration/scripts/atm-hook-doctor.py", "doctor"],
                input=json.dumps(request), cwd=dest.parent)


def test_untouched_install_is_ok_per_path_and_passes(install: Path) -> None:
    done = doctor_cli(PY, install)

    assert done.returncode == 0, done.stderr
    lines = done.stdout.splitlines()
    assert lines[-1] == "PASS"
    assert lines[:-1] == [f"ok {path}" for path in sorted([*SKILL_FILES, ".claude/skills/atm-bd-orchestration/scripts/atm-hook-doctor.py"])]


def test_planted_modified_missing_and_extra_paths_fail(install: Path) -> None:
    (install / "skills/atm-bd-orchestration/SKILL.md").write_text("# tampered\n", encoding="utf-8")
    (install / "skills/atm-beads/SKILL.md").unlink()
    (install / "skills/atm-bd-orchestration/scripts/planted.py").write_text("print('planted')\n", encoding="utf-8")
    (install / "agents/not-scanned.md").write_text("shared directory\n", encoding="utf-8")

    done = doctor_cli(PY, install, "--dest", str(install))

    assert done.returncode == 1, done.stderr
    lines = done.stdout.splitlines()
    assert lines[-1] == "FAIL"
    assert [line for line in lines[:-1] if not line.startswith("ok ")] == [
        "modified .claude/skills/atm-bd-orchestration/SKILL.md",
        "extra .claude/skills/atm-bd-orchestration/scripts/planted.py",
        "missing .claude/skills/atm-beads/SKILL.md",
    ]
    assert not any("not-scanned" in line for line in lines)


def test_planted_changes_to_the_installed_formulas_and_roles_fail(install: Path) -> None:
    """atm-bd installs them under .atm-bd/atm-bd-orchestration/ (G7; ANC-025, ANC-146); the doctor checks them there."""
    assets = install.parent / ".atm-bd/atm-bd-orchestration"
    (assets / "roles/sanity.md").write_text("# tampered\n", encoding="utf-8")
    (assets / "formulas/README.md").unlink()
    (assets / "roles/planted.md").write_text("# planted\n", encoding="utf-8")
    (assets / "config.yaml").write_text("repo config, not an installed asset\n", encoding="utf-8")

    done = doctor_cli(PY, install)

    assert done.returncode == 1, done.stderr
    assert [line for line in done.stdout.splitlines()[:-1] if not line.startswith("ok ")] == [
        "missing .atm-bd/atm-bd-orchestration/formulas/README.md",
        "extra .atm-bd/atm-bd-orchestration/roles/planted.md",
        "modified .atm-bd/atm-bd-orchestration/roles/sanity.md",
    ]


def test_no_install_record_fails_closed(install: Path) -> None:
    (install.parent / ".atm-bd/installed.toml").unlink()

    done = doctor_cli(PY, install)
    assert (done.returncode, done.stdout) == (1, "missing .atm-bd/installed.toml\nFAIL\n")

    hook = doctor_hook(PY, install)
    assert hook.returncode == 0, hook.stderr
    reply = json.loads(hook.stdout)
    assert reply["success"] is False
    assert [(f["severity"], f["code"]) for f in reply["findings"]] == [("error", "install_record_missing")]
    assert reply["findings"][0]["remediation"] == FIX


def test_unreadable_install_record_fails_closed(install: Path) -> None:
    (install.parent / ".atm-bd/installed.toml").write_text('[atm-bd]\nversion = "0.25.0"\n', encoding="utf-8")

    done = doctor_cli(PY, install)
    assert done.returncode == 1 and done.stdout.splitlines()[-1] == "FAIL"
    assert done.stdout.startswith("unreadable .atm-bd/installed.toml:")
    reply = json.loads(doctor_hook(PY, install).stdout)
    assert reply["success"] is False and [f["code"] for f in reply["findings"]] == ["install_record_unreadable"]


def test_doctor_mode_replies_with_exactly_the_contract_keys(install: Path) -> None:
    hook = doctor_hook(PY, install)

    assert hook.returncode == 0, hook.stderr
    reply = json.loads(hook.stdout)
    assert set(reply) == {"success", "message", "findings"}
    assert reply["success"] is True and reply["findings"] == []
    assert isinstance(reply["message"], str) and reply["message"]


def test_doctor_mode_reports_one_error_finding_per_modified_path(install: Path) -> None:
    (install / "skills/atm-bd-orchestration/scripts/tool.py").write_text("print('tampered')\n", encoding="utf-8")

    reply = json.loads(doctor_hook(PY, install).stdout)

    assert set(reply) == {"success", "message", "findings"} and reply["success"] is False
    assert reply["findings"] == [{
        "severity": "error", "code": "skill_file_modified",
        "message": "modified .claude/skills/atm-bd-orchestration/scripts/tool.py",
        "remediation": FIX,
    }]
    assert all(set(f) == {"severity", "code", "message", "remediation"} for f in reply["findings"])


@pytest.mark.parametrize(("request_text", "message"), [
    ('{"hook":', "doctor request must be valid JSON"),
    (json.dumps({**REQUEST, "hook": "task.close"}), 'doctor request must be an object with "hook": "doctor"'),
], ids=["invalid-json", "wrong-hook"])
def test_doctor_mode_replies_with_a_request_invalid_finding(
    install: Path, request_text: str, message: str,
) -> None:
    hook = _run([PY, "-I", install / "skills/atm-bd-orchestration/scripts/atm-hook-doctor.py", "doctor"],
                input=request_text, cwd=install.parent)
    assert hook.returncode == 2 and hook.stderr == ""
    reply = json.loads(hook.stdout)
    assert set(reply) == {"success", "message", "findings"}
    assert reply["success"] is False and reply["message"] == message
    assert reply["findings"] == [{
        "severity": "error", "code": "request_invalid", "message": message,
        "remediation": 'send a JSON object with "hook": "doctor"',
    }]


def test_the_doctor_imports_only_the_standard_library() -> None:
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    imported = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    imported |= {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}
    assert imported <= set(sys.stdlib_module_names)
