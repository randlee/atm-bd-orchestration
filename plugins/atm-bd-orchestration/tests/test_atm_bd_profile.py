"""`atm-bd install atm-bd-orchestration`: the core install of assets/, plus the starter repository config.

Needs the atm-bd framework and this package installed in one interpreter (`just test-atm-bd-profile`);
skipped, and says so, without them.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

cli = pytest.importorskip("atm_bd.cli", reason="the atm-bd framework is not installed; profile not verified")
CONFIG = Path(".atm-bd/atm-bd-orchestration/config.yaml")


@pytest.fixture(autouse=True)
def bead_prefix(monkeypatch):
    """atm-bd records the repository's bead prefix at install (`bd config get issue_prefix`); no Beads here."""
    monkeypatch.setattr("atm_bd.repo_config._prefix", lambda repo: "myp")


@pytest.fixture(autouse=True)
def quality_policy(tmp_path):
    """Without a quality policy atm-bd warns on a profile with a quality-mgr role (ANC-128); write one so installs are clean."""
    policy = tmp_path / ".claude/project/quality-policy.md"
    policy.parent.mkdir(parents=True)
    policy.write_text("# Quality Policy\n", encoding="utf-8")


def run_atm_bd(repo: Path, capsys) -> tuple[int, str]:
    rc = cli.main(["install", "atm-bd-orchestration", "--repo", str(repo)])
    return rc, capsys.readouterr().out


def test_the_profile_is_installed():
    from atm_bd import plugins

    assert plugins.specs()["atm-bd-orchestration"] == "atm_bd_orchestration.atm_bd_profile:PhaseProfile"


def test_the_installed_roles_toml_names_an_existing_file_for_every_role():
    import tomllib

    import atm_bd_orchestration

    assets = Path(atm_bd_orchestration.__file__).parent / "assets"  # where atm-bd looks: the package's assets/
    roles = tomllib.loads((assets / "roles.toml").read_text(encoding="utf-8"))["roles"]
    assert roles and all((assets / file).is_file() for file in roles.values()), roles


def test_install_places_the_skills_and_the_starter_config_and_names_the_keys_to_fill(tmp_path, capsys):
    import atm_bd_orchestration

    rc, out = run_atm_bd(tmp_path, capsys)
    assert rc == 0, out
    kit = Path(cli.__file__).parent / "skills"
    for skill in ("atm-beads", "plan-hardening"):  # from the atm-bd kit; this package ships no copy
        assert (tmp_path / ".claude/skills" / skill / "SKILL.md").read_bytes() == (kit / skill / "SKILL.md").read_bytes()
        assert not (Path(atm_bd_orchestration.__file__).parent / "assets/skills" / skill).exists()
    starter = Path(atm_bd_orchestration.__file__).parent / "config" / "config.yaml"
    assert (tmp_path / CONFIG).read_bytes() == starter.read_bytes()
    assert f"wrote {CONFIG}; set test_command, lint_command, policy_path, reviewers_round1 there" in out


def test_a_second_install_keeps_the_repository_config(tmp_path, capsys):
    assert run_atm_bd(tmp_path, capsys)[0] == 0
    (tmp_path / CONFIG).write_text("test_command: just test\n", encoding="utf-8")
    rc, out = run_atm_bd(tmp_path, capsys)
    assert rc == 0, out
    assert (tmp_path / CONFIG).read_text(encoding="utf-8") == "test_command: just test\n"
    assert "wrote" not in out


DOCTOR = Path(".claude/skills/atm-bd-orchestration/scripts/atm-hook-doctor.py")


def run_doctor(repo: Path):
    import subprocess
    import sys

    return subprocess.run([sys.executable, "-I", str(repo / DOCTOR)], capture_output=True, text=True, check=False,
                          cwd=repo, timeout=120)


def test_the_doctor_passes_on_a_fresh_install(tmp_path, capsys):
    assert run_atm_bd(tmp_path, capsys)[0] == 0
    done = run_doctor(tmp_path)
    assert (done.returncode, done.stdout.splitlines()[-1]) == (0, "PASS"), done.stdout + done.stderr


def test_the_doctor_fails_on_a_tampered_file(tmp_path, capsys):
    assert run_atm_bd(tmp_path, capsys)[0] == 0
    skill = tmp_path / ".claude/skills/atm-bd-orchestration/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "tampered\n", encoding="utf-8")
    done = run_doctor(tmp_path)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "modified .claude/skills/atm-bd-orchestration/SKILL.md" in done.stdout.splitlines()
    assert done.stdout.splitlines()[-1] == "FAIL"


def test_console_runs_the_console_for_the_phase_in_the_beads_repo(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from atm_bd_orchestration.atm_bd_profile import PhaseProfile

    from atm_bd_console import cli as console_cli

    monkeypatch.chdir(Path.cwd())  # restores the cwd the profile changes
    calls = []
    monkeypatch.setattr(console_cli, "main", lambda argv: calls.append((argv, Path.cwd())) or 7)
    ctx = SimpleNamespace(config=SimpleNamespace(phase="x1"), beads_repo=tmp_path, argv=["--github", "off"])
    assert PhaseProfile().console(ctx) == 7
    assert calls == [(["console", "--phase", "x1", "--github", "off"], tmp_path)]


def test_queues_groups_the_console_queue_rows(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from atm_bd_orchestration.atm_bd_profile import PhaseProfile

    from atm_bd_console import queues

    rows = {"in_flight": [{"id": "p-1"}], "needs_qa": [{"id": "p-2"}], "not_ready": [{"id": "p-3"}],
            "container_closable": [{"id": "p-4"}]}
    seen = []
    monkeypatch.setattr(queues, "build", lambda args, repo: seen.append((args.phase, repo)) or {"queues": rows})
    ctx = SimpleNamespace(config=SimpleNamespace(phase="x1"), beads_repo=tmp_path, argv=[])
    result = PhaseProfile().queues(ctx)
    assert seen == [("x1", tmp_path)]
    assert (result.ready, result.in_flight, result.blocked) == (["p-2", "p-4"], ["p-1"], ["p-3"])
    assert result.next_actions == [["Sanity PASS -> needs QA dispatch", "lead -> quality-mgr", "p-2"],
                                   ["All children closed -> close it", "lead", "p-4"]]


CLAUDE_PATH = re.compile(
    r"(?:\.claude/skills|\.atm-bd)/(?:atm-bd-orchestration|atm-beads|plan-hardening)/[A-Za-z0-9_./-]+[A-Za-z0-9_]")
# atm-bd 0.25.21 installs these folders, and a skill's top-level *.j2 as templates, once under
# .atm-bd/<profile>/ for every skill of the profile (ANC-025, ANC-146).
LINK = re.compile(r"\]\(([^)#\s]+)")
MOVED_KINDS = frozenset({"templates", "formulas", "resources"})  # G7 + atm-bd 0.25.32: the other prose kinds and roles/ stay in the skill folder


def installed(rel: str) -> Path:
    """Where atm-bd installs a package file named by its manifest path, relative to the repository."""
    parts = Path(rel).parts
    if parts[0] == "skills" and len(parts) > 3 and parts[2] in MOVED_KINDS:
        return Path(".atm-bd/atm-bd-orchestration", *parts[2:])
    if parts[0] == "skills" and len(parts) == 3 and parts[2].endswith(".j2"):
        return Path(".atm-bd/atm-bd-orchestration/templates", parts[2])
    return Path(".claude", rel)


def test_every_installed_path_this_package_names_exists(tmp_path, capsys):
    """A `.claude/...` path or relative link in this package's installed docs and templates names a file the install
    (with the atm-bd kit) places: moved files are found where they now live."""
    assert run_atm_bd(tmp_path, capsys)[0] == 0
    manifest = yaml.safe_load((Path(__file__).resolve().parents[1] / "manifest.yaml").read_text(encoding="utf-8"))
    owned = [tmp_path / installed(rel) for group in manifest["artifacts"].values() for rel in group
             if rel.endswith((".md", ".j2"))]
    missing = []
    for doc in owned:
        text = doc.read_text(encoding="utf-8")
        for ref in CLAUDE_PATH.findall(text):
            if not (tmp_path / ref).exists() and not re.search(r"[<{*]", ref):
                missing.append(f"{doc.relative_to(tmp_path)}: {ref}")
        for ref in LINK.findall(text):
            if "://" in ref or re.search(r"[<{*]", ref):
                continue
            if not (doc.parent / ref).exists():
                missing.append(f"{doc.relative_to(tmp_path)}: ({ref})")
    assert missing == []


@pytest.mark.parametrize("order", (("atm-bd-lite", "atm-bd-orchestration"), ("atm-bd-orchestration", "atm-bd-lite")))
def test_lite_and_orchestration_install_together_in_either_order(tmp_path, capsys, order):
    """Neither profile overwrites the other's installed files: the orchestration doctor passes afterwards."""
    for skill in ("sc-gh-stack", "sc-gh-stack-view"):  # lite's prerequisite skills, installed from synaptic-canvas
        (tmp_path / ".claude/skills" / skill).mkdir(parents=True)
        (tmp_path / ".claude/skills" / skill / "SKILL.md").write_text(f"# {skill}\n", encoding="utf-8")
    for profile in order:
        rc = cli.main(["install", profile, "--repo", str(tmp_path)])
        assert rc == 0, (profile, capsys.readouterr())
    done = run_doctor(tmp_path)
    assert (done.returncode, done.stdout.splitlines()[-1]) == (0, "PASS"), done.stdout + done.stderr


def test_the_installed_task_close_hook_declares_the_timeout_atm_requires(tmp_path, capsys):
    """`atm hook register` reads exactly one positive integer TIMEOUT_MS from the module (atm 1.7.2,
    crates/atm/src/commands/hook_module.rs); atm-bd verify checks the same contract when it has it."""
    import ast

    assert run_atm_bd(tmp_path, capsys)[0] == 0
    module = tmp_path / ".claude/skills/atm-bd-orchestration/scripts/task.close.py"
    values = [node.value for node in ast.parse(module.read_text()).body
              if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "TIMEOUT_MS" for t in node.targets)]
    assert len(values) == 1 and isinstance(values[0], ast.Constant) and type(values[0].value) is int
    assert values[0].value > 0
    try:
        from atm_bd.hook_contract import timeout_issues
    except ImportError:  # atm-bd before 0.25.45 has no hook contract check
        return
    assert not timeout_issues(module, "hook")
