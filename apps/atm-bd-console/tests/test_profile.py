"""atm-bd accepts the orchestration profile and mounts its commands on the atm-bd CLI."""
from atm_bd import cli as atm_bd_cli
from atm_bd import phase as atm_bd_phase
from atm_bd import plugins
from atm_bd_types import PhaseConfig

from atm_bd_console import cli, profile
from atm_bd_console.atm_bd import phase_file
from atm_bd_console.result import Ok


def test_atm_bd_loads_the_profile_from_its_entry_point():
    loaded, skipped = plugins.profiles()
    assert [str(error) for error in skipped] == []
    assert isinstance(loaded["atm-bd-orchestration"], profile.Profile)
    assert plugins.load_profile("atm_bd_console.profile:Profile").skill() == "atm-bd-orchestration"


def test_atm_bd_runs_a_mounted_command_through_the_console_parser(monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(cli, "main", lambda argv: seen.append(argv) or 7)
    assert atm_bd_cli.main(["queues", "--phase", "bh", "--all"]) == 7
    assert seen == [["queues", "--phase", "bh", "--all"]]
    assert capsys.readouterr().err == ""  # no command was skipped as a collision with an atm-bd command



def test_atm_bd_loads_an_orchestration_phase_file_and_its_profile(phase_repo):
    """abd-1ua.42: the phase file this package reads is the one atm-bd reads."""
    config = atm_bd_phase.load(phase_repo, "bh")
    assert isinstance(config, PhaseConfig), config
    assert (config.phase, config.team, config.phase_lead) == ("bh", "atm-dev", "fenix")
    assert config.integration_branch == "integrate/phase-bh"
    spec = f"{config.plugin.profile.package}:{config.plugin.profile.class_name}"
    assert isinstance(plugins.load_profile(spec), profile.Profile)
    read = phase_file(str(phase_repo), "bh")
    assert isinstance(read, Ok) and read.value.root_id == config.plugin.settings["root"]
