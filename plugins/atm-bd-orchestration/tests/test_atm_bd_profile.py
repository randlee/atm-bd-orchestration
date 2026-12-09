"""`atm-bd install atm-bd-orchestration` installs exactly what install.py installs.

Needs the atm-bd framework and this package installed in one interpreter (`just test-atm-bd-profile`);
skipped, and says so, without them. The option and refusal cases are copied from test_install.py,
run through `atm-bd install` instead of install.py.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from test_install import QA, current_installer_tools, lock, make_repo, needs_sc_compose, run, sha, snapshot  # noqa: F401 - autouse fake atm, bd, jq

cli = pytest.importorskip("atm_bd.cli", reason="the atm-bd framework is not installed; profile not verified")
RECORD = (".atm-bd/installed.toml", ".atm-bd/python")  # the framework's record, which every atm-bd install writes


def run_atm_bd(repo: Path, *extra: str, capsys=None):
    rc = cli.main(["install", "atm-bd-orchestration", "--repo", str(repo), *extra])
    err = capsys.readouterr().err if capsys else ""
    return rc, err


def test_the_profile_is_installed():
    from atm_bd import plugins

    assert plugins.specs()["atm-bd-orchestration"] == "atm_bd_orchestration.atm_bd_profile:PhaseProfile"


def test_the_installed_roles_toml_names_an_existing_file_for_every_role():
    import tomllib

    import atm_bd_orchestration

    assets = Path(atm_bd_orchestration.__file__).parent / "assets"  # where atm-bd looks: the package's assets/
    roles = tomllib.loads((assets / "roles.toml").read_text(encoding="utf-8"))["roles"]
    assert roles and all((assets / file).is_file() for file in roles.values()), roles


@needs_sc_compose
def test_atm_bd_install_matches_install_py_byte_for_byte(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert run(repo, *QA, target="", capsys=capsys)[0] == 0
    expected = snapshot(repo)
    modes = {path: (repo / path).stat().st_mode for path in expected}
    shutil.rmtree(repo)
    repo = make_repo(tmp_path)  # the same path, so rendered paths agree
    rc, err = run_atm_bd(repo, *QA, capsys=capsys)
    assert rc == 0, err
    actual = snapshot(repo)
    assert all(path in actual for path in RECORD)
    for path in RECORD:
        del actual[path]
    assert sorted(actual) == sorted(expected)
    assert [path for path in expected if actual[path] != expected[path]] == []
    assert [path for path in expected if (repo / path).stat().st_mode != modes[path]] == []


# ---------------------------------------------------------------- options


@needs_sc_compose
def test_a_harness_dest_installs_that_harness_alone(tmp_path, capsys):
    repo = make_repo(tmp_path)
    rc, err = run_atm_bd(repo, *QA, "--dest", str(repo / ".cursor"), capsys=capsys)
    assert rc == 0, err
    assert (repo / ".cursor/skills/atm-beads/SKILL.md").is_file()
    assert not (repo / ".claude/skills").exists() and not (repo / ".codex").exists()


@needs_sc_compose
def test_codex_installs_codex_skills_alone(tmp_path, capsys):
    repo = make_repo(tmp_path)
    rc, err = run_atm_bd(repo, *QA, "--codex", capsys=capsys)
    assert rc == 0, err
    assert (repo / ".codex/skills/atm-beads/SKILL.md").is_file() and not (repo / ".codex/agents").exists()
    assert not (repo / ".claude/skills").exists() and not (repo / ".cursor").exists()


@needs_sc_compose
def test_set_wins_over_the_registry(tmp_path, capsys):
    repo = make_repo(tmp_path)
    rc, err = run_atm_bd(repo, *QA, "--set", "test_command=make check", capsys=capsys)
    assert rc == 0, err
    assert "test_command: \"make check\"" in (repo / ".claude/project/atm-bd-orchestration.yaml").read_text()


@needs_sc_compose
def test_foreign_file_at_a_shipped_path_fails(tmp_path, capsys):
    repo = make_repo(tmp_path)
    (repo / ".claude/agents/dev-sanity.md").write_text("the repository's own agent\n")
    rc, err = run_atm_bd(repo, *QA, capsys=capsys)
    assert rc == 1 and ".claude/agents/dev-sanity.md exists and is not owned by atm-bd-orchestration" in err
    assert "rerun with --overwrite" in err
    assert (repo / ".claude/agents/dev-sanity.md").read_text() == "the repository's own agent\n"
    rc, err = run_atm_bd(repo, *QA, "--overwrite", capsys=capsys)
    assert rc == 0, err
    assert "warning: .claude/agents/dev-sanity.md" in err
    [backup] = [p for p in (repo / ".backup").iterdir() if p.name != ".gitignore"]
    assert (backup / ".claude/agents/dev-sanity.md").read_text() == "the repository's own agent\n"
    assert (repo / ".backup/.gitignore").read_text() == "*\n"
    assert lock(repo)["files"][".claude/agents/dev-sanity.md"] == sha((repo / ".claude/agents/dev-sanity.md").read_bytes())


# ---------------------------------------------------------------- refusals (nothing written)


@needs_sc_compose
def test_missing_variable_fails_naming_it(tmp_path, capsys):
    repo = make_repo(tmp_path, drop=("test_command", "adr_globs"))
    before = snapshot(repo)
    rc, err = run_atm_bd(repo, *QA, capsys=capsys)
    assert rc == 1
    assert "missing required variable(s): " in err and "test_command" in err and "adr_globs" in err
    assert ".claude/agents/registry.yaml test_command (or --set test_command=...)" in err
    assert "install.py refused; fix what it names, then rerun `atm-bd install atm-bd-orchestration`." in err
    assert snapshot(repo) == before


@needs_sc_compose
def test_unknown_set_fails_the_install(tmp_path, capsys):
    repo = make_repo(tmp_path)
    rc, err = run_atm_bd(repo, *QA, "--set", "bogus_var=1", capsys=capsys)
    assert rc == 1 and "unknown --set variable(s): bogus_var" in err
    assert not (repo / ".claude/project/atm-bd-orchestration.lock.json").exists()


@needs_sc_compose
def test_missing_reviewer_agent_fails(tmp_path, capsys):
    repo = make_repo(tmp_path, agents=("quality-mgr", "req-qa"))
    rc, err = run_atm_bd(repo, *QA, capsys=capsys)
    assert rc == 1
    assert "no .claude/agents/<name>.md for: arch-qa (reviewers_round1)" in err
    assert not (repo / ".claude/skills").exists()


@needs_sc_compose
@pytest.mark.parametrize("mode", ["embedded", None])
def test_non_server_beads_fails(tmp_path, capsys, mode):
    repo = make_repo(tmp_path, dolt_mode=mode or "server")
    if mode is None:
        (repo / ".beads/metadata.json").unlink()
    rc, err = run_atm_bd(repo, *QA, capsys=capsys)
    assert rc == 1 and "BEADS_NOT_SERVER_MODE" in err
    assert (f"dolt_mode '{mode}', not 'server'" in err) if mode else ("metadata.json not found" in err)
    assert not (repo / ".claude/skills").exists()


@needs_sc_compose
def test_the_global_session_hooks_are_not_written(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert run_atm_bd(repo, *QA, capsys=capsys)[0] == 0
    home = Path.home()
    assert [p for p in (".claude/settings.json", ".codex/hooks.json", ".cursor/hooks.json") if (home / p).exists()] == []
    assert json.loads((repo / ".beads/metadata.json").read_text())["dolt_mode"] == "server"
