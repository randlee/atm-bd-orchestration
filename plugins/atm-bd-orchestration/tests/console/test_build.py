from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from shutil import copytree, which

import pytest
from process_helpers import PROCESS_TIMEOUT, build_command
from process_helpers import run_process as run

from atm_bd_console import __version__, build, git_source
from atm_bd_console.build import display_identity
from atm_bd_console.result import CommandFailed, Err, Ok

UV = which("uv")


@pytest.mark.parametrize("failure", ["timeout", "exit"])
def test_run_reports_stage_and_captured_diagnostics(monkeypatch, failure: str) -> None:
    calls = []

    def failed_run(argv, **kwargs):
        calls.append((argv, kwargs))
        if failure == "timeout":
            raise subprocess.TimeoutExpired(argv, PROCESS_TIMEOUT, output=b"partial output", stderr=b"build stalled")
        return subprocess.CompletedProcess(argv, 7, stdout="partial output", stderr="build stalled")

    monkeypatch.setattr(subprocess, "run", failed_run)
    with pytest.raises(pytest.fail.Exception, match="wheel build:.*partial output.*build stalled"):
        run("wheel build", ["uv", "build"])
    assert len(calls) == 1
    assert calls[0][1]["timeout"] == PROCESS_TIMEOUT
    assert calls[0][1]["capture_output"] and calls[0][1]["text"]


def test_run_can_return_an_expected_command_failure(monkeypatch) -> None:
    result = subprocess.CompletedProcess(["uv", "build"], 1, stdout="", stderr="expected refusal")
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: result)
    assert run("rejected build", ["uv", "build"], check=False) is result


def test_build_command_is_offline_and_uses_provisioned_interpreter() -> None:
    argv = build_command("--wheel")
    assert "--offline" in argv and "--no-python-downloads" in argv and "--no-build-isolation" in argv
    assert argv[argv.index("--python") + 1] == sys.executable


def git(repo: Path, *args: str) -> None:
    run(f"git {' '.join(args)}", ["git", "-C", str(repo), *args])


def test_display_identity_changes_per_commit_and_marks_dirty_checkouts(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    (repo / "build.txt").write_text("one")
    package = repo / "plugins" / "atm-bd-orchestration"
    package.mkdir(parents=True)
    (package / "pyproject.toml").write_text("[project]\nname = 'console'\n")
    git(repo, "add", "build.txt", "plugins")
    git(repo, "commit", "-m", "one")
    first = display_identity(repo)
    (repo / "build.txt").write_text("two")
    git(repo, "commit", "-am", "two")
    second = display_identity(repo)
    (repo / "build.txt").write_text("dirty")

    assert first != second
    assert second.startswith(".".join(__version__.split(".")[:2]) + ".") and "+g" in second
    assert display_identity(repo).endswith("-dirty")
    git(repo, "add", "build.txt")
    assert display_identity(repo).endswith("-dirty")
    git(repo, "reset", "--", "build.txt")
    (repo / "untracked.txt").write_text("dirty")
    assert display_identity(repo).endswith("-dirty")


def test_display_identity_is_the_version_for_an_installed_wheel(tmp_path: Path) -> None:
    assert display_identity(tmp_path) == __version__


def test_display_identity_rejects_package_copied_under_a_foreign_git_root(tmp_path: Path, monkeypatch) -> None:
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    git(foreign, "init")
    git(foreign, "config", "user.email", "test@example.com")
    git(foreign, "config", "user.name", "Test")
    (foreign / "foreign.txt").write_text("one")
    git(foreign, "add", "foreign.txt")
    git(foreign, "commit", "-m", "foreign")
    copied = foreign / "plugins" / "atm-bd-orchestration" / "atm_bd_console"
    copytree(Path(build.__file__).resolve().parent, copied)
    monkeypatch.setattr(build, "__file__", str(copied / "build.py"))

    assert build.display_identity() == __version__


def test_display_identity_keeps_the_full_form_in_a_checkout() -> None:
    shown = display_identity()
    assert shown.startswith(f"{__version__}+g")
    assert shown.removesuffix("-dirty").removeprefix(f"{__version__}+g").isalnum()  # sha only, no commit count


class _Out:
    def __init__(self, stdout: str) -> None:
        self.stdout = stdout


@pytest.mark.parametrize("failing", ["rev-parse", "status"])
def test_failed_git_read_is_not_shown_as_a_clean_identity_and_is_logged(tmp_path: Path, monkeypatch, failing) -> None:
    (tmp_path / "plugins" / "atm-bd-orchestration").mkdir(parents=True)
    (tmp_path / "plugins" / "atm-bd-orchestration" / "pyproject.toml").write_text("")
    failure = CommandFailed("command_failed", ("git", failing, "--x"), 128, "fatal: boom", "check the git repository and retry")
    outputs = {"--show-toplevel": str(tmp_path), "--short": "abc1234", "--porcelain": ""}

    def fake_run(repo, *args, **kwargs):
        if args[0] == failing and "--show-toplevel" not in args:
            return Err(failure)
        return Ok(_Out(next(v for k, v in outputs.items() if k in args)))

    events = []

    class Logger:
        def event(self, action, **fields):
            events.append((action, fields))
            return Ok(None)

    monkeypatch.setattr(git_source, "_run", fake_run)
    monkeypatch.setattr(build, "create_console_logger", lambda root: Ok(Logger()))
    shown = display_identity(tmp_path)

    if failing == "status":
        assert shown == f"{__version__}+gabc1234-dirty?"
    else:
        assert shown == f"{__version__}+unknown"
    [(action, fields)] = events
    assert action == "error" and fields["error"]["argv"] == ("git", failing, "--x")
    assert fields["error"]["code"] == 128 and "fatal: boom" in fields["message"]
