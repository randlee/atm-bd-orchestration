"""atm-bd finds the orchestration profile by name and calls its eight methods."""
from types import SimpleNamespace
from typing import cast

import pytest
from atm_bd import phase as atm_bd_phase
from atm_bd import plugins
from atm_bd.profile import CoreProfile
from atm_bd_types import PhaseConfig, PhaseContext

from atm_bd_console import __version__, cli, profile, skill
from atm_bd_console.atm_bd import phase_file
from atm_bd_console.result import Ok


def test_atm_bd_resolves_the_profile_by_name_and_lists_its_version():
    assert isinstance(plugins.resolve("atm-bd-orchestration"), profile.Profile)
    manifest = (plugins.registry()["atm-bd-orchestration"] / "profile.toml").read_text()
    assert 'name = "atm-bd-orchestration"' in manifest and f'version = "{__version__}"' in manifest


def test_console_runs_the_console_parser_for_the_phase(monkeypatch):
    seen = []
    monkeypatch.setattr(cli, "main", lambda argv: seen.append(argv) or 7)
    ctx = cast(PhaseContext, SimpleNamespace(config=SimpleNamespace(phase="bh"), argv=["--dry-run"]))
    assert profile.Profile().console(ctx) == 7
    assert seen == [["console", "--phase", "bh", "--dry-run"]]


def test_cron_runs_one_monitor_tick_for_the_phase_and_fails_when_the_tick_fails(monkeypatch):
    seen, status = [], [0, 3]
    monkeypatch.setattr(cli, "main", lambda argv: seen.append(argv) or status.pop(0))
    ctx = cast(PhaseContext, SimpleNamespace(config=SimpleNamespace(phase="bh"), argv=["--dry-run"]))
    assert profile.Profile().cron(ctx) == []
    with pytest.raises(ValueError, match="the cron tick failed"):
        profile.Profile().cron(ctx)
    assert seen == [["cron", "--phase", "bh", "--dry-run"]] * 2


def test_install_gives_the_core_its_flags_and_the_skill_installer_the_rest(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(CoreProfile, "install", lambda self, ctx: calls.append(("core", ctx.argv)) or [])
    monkeypatch.setattr(skill, "run", lambda argv: calls.append(("skill", argv)) or 0)
    ctx = cast(PhaseContext, SimpleNamespace(profile="atm-bd-orchestration", beads_repo=tmp_path, argv=["--rust", "--set", "a=b"]))
    assert profile.Profile().install(ctx) == []
    assert calls == [("core", ["--rust"]), ("skill", ["--dest", str(tmp_path), "--set", "a=b"])]


def test_atm_bd_loads_an_orchestration_phase_file_and_its_profile(phase_repo):
    """abd-1ua.42: the phase file this package reads is the one atm-bd reads."""
    config = atm_bd_phase.load(phase_repo, "bh")
    assert isinstance(config, PhaseConfig), config
    assert (config.phase, config.team, config.phase_lead) == ("bh", "atm-dev", "fenix")
    assert config.integration_branch == "integrate/phase-bh"
    assert isinstance(plugins.resolve(config.plugin.profile), profile.Profile)
    read = phase_file(str(phase_repo), "bh")
    assert isinstance(read, Ok) and read.value.root_id == config.plugin.settings["root"]
