"""The atm-bd profile for atm-bd-orchestration: the core install, plus the starter repository config."""

from __future__ import annotations

import shutil
from pathlib import Path

from atm_bd.profile import AtmCommand, CoreProfile, PhaseContext

STARTER = Path(__file__).parent / "config" / "config.yaml"
CONFIG = Path(".atm-bd/atm-bd-orchestration/config.yaml")
FILL_IN = ("test_command", "lint_command", "policy_path", "reviewers_round1")


class PhaseProfile(CoreProfile):
    """Install copies assets/ (the core default) and the starter config when the repository has none."""

    def install(self, ctx: PhaseContext) -> list[AtmCommand]:
        commands = super().install(ctx)
        target = ctx.beads_repo / CONFIG
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(STARTER, target)
            print(f"{ctx.profile}: wrote {CONFIG}; set {', '.join(FILL_IN)} there before the first phase.")
        return commands
