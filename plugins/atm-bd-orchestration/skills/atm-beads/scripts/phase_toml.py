"""Read `.atm-bd/phase-<x>.toml` in the atm-bd format for the skill scripts.

atm-bd owns the shared keys (`phase`, `team`, `phase-lead`, `external_repo`, `integration_branch`);
orchestration's keys (`plan`, `root`, `templates`) live under `[plugin]`. The result is one flat table:
the `[plugin]` settings plus `lead`, `team`, `integration_branch` and `code_checkout` (from `external_repo`).
"""
from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

LEGACY_KEYS = ("lead", "plan", "root", "templates", "code_checkout")
SHARED = (("phase-lead", "lead"), ("team", "team"), ("integration_branch", "integration_branch"),
          ("external_repo", "code_checkout"))


def flatten(path: Path, data: dict[str, Any]) -> dict[str, Any]:
    """The flat table of a parsed phase file; ValueError names the keys to move for an old-format file."""
    legacy = [key for key in LEGACY_KEYS if key in data]
    if legacy:
        phase = Path(path).stem.removeprefix("phase-")
        raise ValueError(
            f"{path}: move {', '.join(legacy)} to the atm-bd format: phase = \"{phase}\", team, "
            "phase-lead = <lead>, external_repo = <code_checkout>, integration_branch at top level; "
            "plan, root and templates under [plugin] with profile = \"atm-bd-orchestration\"")
    plugin = data.get("plugin")
    if not isinstance(plugin, dict):
        raise ValueError(f"{path}: add a [plugin] table with profile = \"atm-bd-orchestration\"")
    flat: dict[str, Any] = {key: value for key, value in plugin.items() if key != "profile"}
    flat.update({name: data[field] for field, name in SHARED if field in data})
    return flat


def read(path: Path) -> dict[str, Any]:
    """Parse and flatten one phase file; OSError and tomllib.TOMLDecodeError propagate unchanged."""
    return flatten(path, tomllib.loads(Path(path).read_text(encoding="utf-8")))


def render(phase: str, flat: dict[str, Any]) -> str:
    """A flat table written in the atm-bd format: the inverse of `flatten`."""
    shared = {name: field for field, name in SHARED}
    line = lambda key, value: f"{key} = {json.dumps(value, ensure_ascii=False)}\n"  # noqa: E731
    text = line("phase", phase) + "".join(line(shared[key], value) for key, value in flat.items() if key in shared)
    text += '\n[plugin]\nprofile = "atm-bd-orchestration"\n'
    text += "".join(line(key, value) for key, value in flat.items() if key not in shared and key != "templates")
    if "templates" in flat:
        text += "\n[plugin.templates]\n" + "".join(line(key, value) for key, value in flat["templates"].items())
    return text
