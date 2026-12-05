"""atm-bd accepts the orchestration profile and mounts its commands on the atm-bd CLI."""
from atm_bd import cli as atm_bd_cli
from atm_bd import plugins

from atm_bd_console import cli, profile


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

