#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["atm-bd>=0.25.2", "pydantic>=2", "pyyaml", "sc-compose>=1.9.0", "sc-composer-beads>=1.9.0"]
# ///
"""Repository and phase settings used by atm-bd tools for their own calls."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "atm-beads/scripts"))
import sprint_index_common
import repo_config


@dataclass(frozen=True)
class PhaseSettings:
    team: str
    lead: str
    beads_dir: Path
    code_checkout: Path | None
    tool_identity: str


class PhaseSettingsError(ValueError):
    """Phase or repository settings needed for an internal atm-bd call are invalid."""


def beads_directory(repo_root: Path, phase: str | None = None) -> Path:
    """Resolve beads storage from the planning repository, with or without a phase."""
    root = Path(repo_root).resolve()
    if phase is not None:
        return phase_settings(root, phase).beads_dir
    return root / ".beads"


def phase_settings(repo_root: Path, phase: str) -> PhaseSettings:
    root = Path(repo_root).resolve()
    phase_path = root / ".atm-bd" / f"phase-{phase}.toml"
    try:
        phase_data = sprint_index_common.read_phase_file(phase_path)
    except (OSError, UnicodeError, ValueError) as exc:
        raise PhaseSettingsError(f"cannot read phase-lead and team from {phase_path}: {exc}") from exc

    lead = str(phase_data["lead"])
    team = str(phase_data["team"])
    checkout_value = phase_data.get("code_checkout")
    checkout = (root / checkout_value).resolve() if checkout_value else None
    try:
        configured_identity = repo_config.load(root).get("tool_identity", "atm-bd@tool")
    except repo_config.ConfigError as exc:
        raise PhaseSettingsError(str(exc)) from exc
    if not isinstance(configured_identity, str) or not configured_identity.strip():
        raise PhaseSettingsError(f"{repo_config.RELATIVE_PATH}: tool_identity must be a nonempty <identity>@<team> address")

    return PhaseSettings(team.strip(), lead.strip(), root / ".beads", checkout, configured_identity.strip())
