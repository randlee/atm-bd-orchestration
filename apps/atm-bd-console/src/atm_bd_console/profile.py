"""atm-bd-orchestration as an atm-bd profile: the `atm_bd.plugins` entry point names this class."""
from __future__ import annotations

from pathlib import Path

# name -> the one-line summary `atm-bd --help` shows. `cli.main` owns each command's own arguments.
COMMANDS = {
    "queues": "show phase bead queues",
    "console": "run the orchestration console for a phase",
    "cron": "run one tick and exit",
    "show": "show the last recorded snapshot of a phase",
    "snapshot": "record one snapshot of a phase and exit",
    "skill": "install or list atm-bd-orchestration skills",
}


class Profile:
    """The PhaseProfile contract of atm-bd, for orchestration phases."""

    def name(self) -> str:
        return "orchestration"

    def skill(self) -> str:
        return "atm-bd-orchestration"

    def assets(self) -> Path:
        # The skills are rendered per repository by `atm-bd skill install`, not copied: nothing to copy here.
        return Path(__file__).parent / "profile_assets"

    def roles(self) -> dict[str, str]:
        return {}

    def languages(self) -> list[str]:
        return []

    def hooks(self) -> list:
        return []

    def crons(self) -> list:
        return []

    def validate(self, _ctx) -> list:
        return []

    def start(self, _ctx) -> None:
        return None

    def stop(self, _ctx) -> None:
        return None

    def install(self, _repo: Path):
        return None

    def verify_dev_evidence(self, _ctx, _req, _bead):
        return None

    def decide(self, _facts, _params) -> list:
        return []

    def commands(self) -> list[tuple[str, str]]:
        return list(COMMANDS.items())

    def run_command(self, name: str, argv: list[str]) -> int:
        from .cli import main

        return main([name, *argv])
