"""task.close.py: the sanity close hook as `atm-bd start` registers it, with its settings from the configuration."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "task.close.py"
spec = importlib.util.spec_from_file_location("task_close_entry", SCRIPT)
assert spec is not None and spec.loader is not None
entry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)


def configured(tmp_path: Path, text: str = "bead_prefix: demo\ndev_sanity_member: dev-sanity\n") -> Path:
    config = tmp_path / ".atm-bd/atm-bd-orchestration/config.yaml"
    config.parent.mkdir(parents=True)
    config.write_text(text)
    return tmp_path


def test_custom_settings_come_from_the_configuration(tmp_path):
    envelope = entry.with_config_custom({"hook": "task.close", "phase": "x"}, configured(tmp_path))
    assert envelope["custom"] == {"task_prefix": "demo-x-", "sanity_agents": ["dev-sanity"]}


def test_registered_custom_settings_win_key_by_key(tmp_path):
    envelope = entry.with_config_custom({"hook": "task.close", "phase": "x", "custom": {"sanity_agents": ["other"]}},
                                        configured(tmp_path))
    assert envelope["custom"] == {"task_prefix": "demo-x-", "sanity_agents": ["other"]}


def test_other_hooks_pass_through_without_reading_the_configuration(tmp_path):
    envelope = {"hook": "task.start", "phase": "x"}
    assert entry.with_config_custom(envelope, tmp_path) is envelope


def test_a_missing_configuration_is_a_named_error(tmp_path):
    with pytest.raises(entry.repo_config.ConfigNotFound):
        entry.with_config_custom({"hook": "task.close", "phase": "x"}, tmp_path)


def test_a_task_outside_the_configured_prefix_is_not_applicable(tmp_path):
    request = {"hook": "task.close", "phase": "x", "team": "t", "caller": {"identity": "dev-sanity"},
               "request": {"task_id": "other-x-1"}}
    result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(request), capture_output=True, text=True,
                            cwd=configured(tmp_path), check=True)
    assert json.loads(result.stdout) == {"result": "not-applicable"}
