"""Package consistency: generated blocks, versions, shipped sources, and the run-time config reader's validation."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import gen_manifest
import pytest
import yaml

PKG = Path(__file__).resolve().parents[1]
REPO_STRINGS = ("sc-observability", "sc-obs", "obs-", "randlee/sc-", "/Users/randlee", "atm-core", "atm-dev")
# An upstream issue link is required at a workaround (CLAUDE.md "Upstream gaps"); it names the tool, not this repository.
UPSTREAM_ISSUE = re.compile(r"https://github\.com/randlee/[\w.-]+/issues/\d+")
VERSIONED_SKILLS = sorted(p for p in PKG.glob("skills/*/SKILL.md")
                          if "version" in yaml.safe_load(p.read_text().split("---\n", 2)[1]))


def manifest() -> dict:
    return yaml.safe_load((PKG / "manifest.yaml").read_text(encoding="utf-8"))


def test_generated_blocks_are_current():
    assert gen_manifest.main(["--check"]) == 0


def test_bead_queues_delegates_to_the_atm_bd_subcommand():
    source = (PKG / "skills/atm-bd-orchestration/scripts/bead-queues").read_text()
    assert source.splitlines() == ["#!/bin/sh", 'exec atm-bd queues "$@"']


def test_manifest_lists_every_skill_and_agent_file():
    assert manifest()["artifacts"] == gen_manifest.tree_artifacts()


def test_no_repo_or_team_specific_strings_in_sources():
    hits = []
    for cat in ("skills", "agents", "config"):
        for path in (PKG / cat).rglob("*"):
            if not path.is_file() or {"node_modules", "__pycache__", ".sc-compose"} & set(path.parts):  # .sc-compose/: gitignored render logs
                continue
            try:
                text = UPSTREAM_ISSUE.sub("", path.read_text(encoding="utf-8"))
            except UnicodeDecodeError:
                continue
            hits += [f"{path.relative_to(PKG)}: {needle}" for needle in REPO_STRINGS if needle in text]
    assert hits == [], "\n".join(hits)


def test_workflow_issue_bead_declares_parent():
    text = (PKG / "skills/atm-bd-orchestration/templates/workflow-issue-bead.json.j2").read_text()
    assert "  - parent\n" in text and "{{ parent | tojson }}" in text


def test_versions_agree():
    version = str(manifest()["version"])
    assert version == "0.22.1"
    assert json.loads((PKG / ".claude-plugin/plugin.json").read_text())["version"] == version
    assert f"## [{version}]" in (PKG / "CHANGELOG.md").read_text()


def test_some_skills_carry_a_version_marker():
    assert VERSIONED_SKILLS, "no SKILL.md carries a version marker"


@pytest.mark.parametrize("skill", VERSIONED_SKILLS, ids=lambda p: p.parent.name)
def test_a_skill_version_marker_is_the_package_version(skill):
    """Drift audits read SKILL.md `version:`; it must be the version plugin.json ships."""
    front = yaml.safe_load(skill.read_text().split("---\n", 2)[1])
    assert str(front["version"]) == json.loads((PKG / ".claude-plugin/plugin.json").read_text())["version"]


@pytest.fixture
def runtime_repo_config():
    path = PKG / "skills/atm-bd-orchestration/scripts/repo_config.py"
    spec = importlib.util.spec_from_file_location("package_test_repo_config", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_starter_config_loads_with_its_defaults(tmp_path, runtime_repo_config):
    path = tmp_path / runtime_repo_config.RELATIVE_PATH
    path.parent.mkdir(parents=True)
    path.write_bytes((PKG / "config" / "config.yaml").read_bytes())
    config = runtime_repo_config.load(tmp_path)
    assert (config["plans_dir"], config["requirements_globs"], config["adr_globs"]) == (
        "docs/plans", ["docs/requirements.md"], ["docs/adr/*.md"])
    assert not set(runtime_repo_config.DISCOVERED) & set(config)


@pytest.mark.parametrize("values, expected", [({}, 5), ({"max_sanity_rounds": 2}, 2)])
def test_max_sanity_rounds_runtime_exposes_default_and_override(tmp_path, runtime_repo_config, values, expected):
    path = tmp_path / runtime_repo_config.RELATIVE_PATH
    path.parent.mkdir(parents=True)
    original = yaml.safe_dump({"bead_prefix": "consumer", **values})
    path.write_text(original)
    config = runtime_repo_config.load(tmp_path)
    assert config["max_sanity_rounds"] == expected
    assert config["bead_prefix"] == "consumer"
    assert path.read_text() == original


@pytest.mark.parametrize("value", [0, -1, True, False, None, 1.5, "2", "", [], {}])
def test_max_sanity_rounds_runtime_rejects_invalid_values(tmp_path, runtime_repo_config, value):
    path = tmp_path / runtime_repo_config.RELATIVE_PATH
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump({"max_sanity_rounds": value}))
    with pytest.raises(runtime_repo_config.ConfigError, match="max_sanity_rounds must be a positive integer") as caught:
        runtime_repo_config.load(tmp_path)
    assert str(path) in str(caught.value)


@pytest.mark.parametrize("value", [0, -1, True, None, 1.5, "2", []])
def test_gate_timeout_s_runtime_rejects_invalid_values(tmp_path, runtime_repo_config, value):
    path = tmp_path / runtime_repo_config.RELATIVE_PATH
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump({"gate_timeout_s": value}))
    with pytest.raises(runtime_repo_config.ConfigError, match="gate_timeout_s must be a positive integer"):
        runtime_repo_config.load(tmp_path)
