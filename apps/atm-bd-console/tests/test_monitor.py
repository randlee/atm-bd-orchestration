"""Profile routing and monitor behavior with controlled tick inputs."""
import ast
from pathlib import Path

import pytest

from atm_bd_console import cli, monitor
from atm_bd_console.result import Err


@pytest.fixture(autouse=True)
def _config_source_stub(monkeypatch):
    from atm_bd_console.result import Ok
    from atm_bd_console.types import Config

    def load(root, phase, **options):
        return Ok(Config(phase, "lead", "atm-dev", options["github"] or "off", options.get("interval_s") or 60,
                         options.get("dry_run", False), options.get("no_fetch", False), str(root),
                         str(Path(root) / ".atm-bd/atm-bd" / f"atm-phase-{phase}")))

    monkeypatch.setattr(cli.config_source, "load_config", load)


def _phase(root, text):
    directory = root / ".atm-bd"
    directory.mkdir(exist_ok=True)
    (directory / "phase-zz.toml").write_text(text, encoding="utf-8")


def test_route_leaves_invalid_phase_ids_to_today_validation(tmp_path):
    calls = []
    args = monitor.MonitorArgs("queues", phase="bad-phase")
    selected = monitor.route(
        tmp_path, args, lambda actual: calls.append(actual) or 0, lambda *items: None
    ).monitor

    assert isinstance(selected, monitor.TodayMonitor)
    assert selected.queues(args) == monitor.Exit.OK
    assert calls == [args]


def test_today_config_is_loaded_once_by_route_for_each_mode(tmp_path, monkeypatch):
    from atm_bd_console.result import NotFound

    monkeypatch.setattr(cli.config_source, "repo_root", lambda: tmp_path)
    calls = []
    error = NotFound("not_found", "phase", "fix")
    def load(root, phase, **options):
        calls.append((root, phase, options))
        return Err(error)
    monkeypatch.setattr(cli.config_source, "load_config", load)
    for mode in ("console", "snapshot", "cron"):
        calls.clear()
        assert cli.main([mode, "--phase", "zz"]) == 3
        assert len(calls) == 1
        root, phase, options = calls[0]
        assert (root, phase) == (tmp_path, "zz")
        assert options["interval_s"] == (cli.config_source.CRON_CADENCE_S if mode == "cron" else None)
        assert options["dry_run"] == (mode == "snapshot")
    calls.clear()
    assert cli.main(["cron", "--phase", "zz", "--interval", "42", "--md-table"]) == 3
    assert len(calls) == 1 and calls[0][2]["interval_s"] == 42 and calls[0][2]["dry_run"]
    tree = ast.parse(Path(cli.__file__).read_text(encoding="utf-8"))
    assert not any(isinstance(node, ast.Attribute) and node.attr == "load_config" for node in ast.walk(tree))
    assert not any(isinstance(node, ast.FunctionDef) and node.name == "_cadence" for node in ast.walk(tree))
