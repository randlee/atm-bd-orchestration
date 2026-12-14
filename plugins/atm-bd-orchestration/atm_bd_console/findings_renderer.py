"""Adapter for the installed sc_render skill dependency."""
from __future__ import annotations

from typing import Any

from .skill_loader import load_skill


def render_findings(repo_root: str, findings: list[dict[str, Any]]) -> str:
    module, _ = load_skill(repo_root, "atm-bd-orchestration/scripts/sc_render.py")
    assets, _ = load_skill(repo_root, "atm-bd-orchestration/scripts/skill_assets.py")
    return str(module.render(assets.asset_dir("templates") / "qa-findings.md.j2", {"findings": findings}))
