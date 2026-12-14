"""Monitor routing with controlled inputs."""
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


def test_every_phase_routes_to_the_console_runner(tmp_path):
    _phase(tmp_path, 'lead="lead"\n')
    args = monitor.MonitorArgs("queues", phase="zz")
    assert isinstance(monitor.route(tmp_path, args, lambda _: 0, lambda *items: None).monitor, monitor.TodayMonitor)


def test_route_leaves_invalid_phase_ids_to_today_validation(tmp_path):
    calls = []
    args = monitor.MonitorArgs("queues", phase="bad-phase")
    selected = monitor.route(
        tmp_path, args, lambda actual: calls.append(actual) or 0, lambda *items: None
    ).monitor

    assert isinstance(selected, monitor.TodayMonitor)
    assert selected.queues(args) == monitor.Exit.OK
    assert calls == [args]


def test_cli_has_one_monitor_route_and_no_specific_profile_names():
    source = Path(cli.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
             and node.func.attr == "route" and isinstance(node.func.value, ast.Name)
             and node.func.value.id == "monitor_source"]
    assert len(calls) == 1
    for path in (Path(cli.__file__), Path(monitor.__file__)):
        source_tree = ast.parse(path.read_text(encoding="utf-8"))
        assert not any(isinstance(node, ast.Constant) and node.value in ("lite", "orchestration")
                       for node in ast.walk(source_tree))


@pytest.mark.parametrize("failure", ["repo", "bd", "atm", "git", "notification"])
def test_console_startup_checks(tmp_path, monkeypatch, failure):
    from atm_bd_console import app
    from atm_bd_console.result import NotFound, Ok
    from atm_bd_console.types import Config

    config = Config("zz", "lead", "atm-dev", "off", 60, True, False,
                    str(tmp_path), str(tmp_path / ".atm-bd/atm-bd/atm-phase-zz"))
    monkeypatch.setattr(cli.config_source, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(cli.config_source, "load_config", lambda *_a, **_kw: Ok(config))
    error = NotFound("not_found", "test", "test fix")
    checks, launched = [], []
    def repo(root, _team):
        checks.append(("repo", root))
        return Err(error) if failure == "repo" else Ok(object())
    def which(command):
        checks.append(("tool", command))
        return None if failure == command else "/fixture/bin"
    def notification(actual):
        checks.append(("notification", actual))
        return error if failure == "notification" else None
    monkeypatch.setattr(cli.atm_bd, "repo_config", repo)
    monkeypatch.setattr(cli.shutil, "which", which)
    monkeypatch.setattr(cli, "_notification_startup_error", notification)
    monkeypatch.setattr(app, "run", lambda actual, _step, _state, startup_error, **_kw: launched.append((actual, startup_error)) or 0)
    assert cli.main(["console", "--phase", "zz"]) == (0 if failure == "notification" else 3)
    assert checks[0] == ("repo", config.repo_root)
    if failure == "notification":
        assert checks[:4] == [("repo", config.repo_root), *(("tool", tool) for tool in ("bd", "atm", "git"))]
        assert checks[4][0] == "notification"
        assert launched == [(checks[4][1], error)]
    else:
        assert not launched


def test_cli_accepts_a_third_monitor_without_concrete_dispatch(monkeypatch, tmp_path):
    calls = []
    class OtherMonitor:
        def queues(self, args):
            calls.append(("queues", args.phase))
            return monitor.Exit.OK
        def snapshot(self, args):
            calls.append(("snapshot", args.phase))
            return monitor.Exit.OK
        def cron(self, args):
            calls.append(("cron", args.phase))
            return monitor.Exit.OK
        def step(self, config, state, force_github, store, cache=None):
            raise AssertionError("step is not needed for this check")
    other = OtherMonitor()
    def select(root, args, command, step):
        return monitor.Route(other, None, "custom-root", other.step, lambda _startup_error: calls.append(("console", args.phase)) or 0)
    monkeypatch.setattr(cli.config_source, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(monitor, "route", select)
    for command in ("queues", "snapshot", "cron", "console"):
        assert cli.main([command, "--phase", "zz"]) == 0
    assert calls == [("queues", "zz"), ("snapshot", "zz"), ("cron", "zz"), ("console", "zz")]
    from atm_bd_console.result import NotFound
    reads = []
    def load(root, root_id):
        reads.append(root_id)
        return Err(NotFound("not_found", root_id, "missing"))
    monkeypatch.setattr(cli, "load_snapshot", load)
    assert cli.main(["show", "--phase", "zz"]) == 2
    assert reads == ["custom-root"]
    source = Path(cli.__file__).read_text(encoding="utf-8")
    assert "PolicyMonitor" not in source and "TodayMonitor" not in source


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
