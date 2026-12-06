"""atm-bd-orchestration as an atm-bd profile: the `atm_bd.plugins` entry point names this class."""
from __future__ import annotations

import argparse

from atm_bd.profile import CoreProfile, PhaseContext, context
from atm_bd_types import AtmCommand


class Profile(CoreProfile):
    """Orchestration overrides what differs from the core defaults: install, cron and console."""

    def install(self, ctx: PhaseContext) -> list[AtmCommand]:
        """The core install (base roles, `--rust`, the install record), then this package's rendered skills.

        `--rust` and `--ref` are the core's; every other option (`--set NAME=VALUE`, `--overwrite`, `--codex`) goes
        to the skill installer.
        """
        from .skill import run

        core = argparse.ArgumentParser(add_help=False)
        core.add_argument("--rust", action="store_true")
        core.add_argument("--ref")
        known, skill_args = core.parse_known_args(ctx.argv)
        core_args = [*(["--rust"] if known.rust else []), *(["--ref", known.ref] if known.ref else [])]
        commands = super().install(context(ctx.profile, ctx.beads_repo, None, core_args))
        if run(["--dest", str(ctx.beads_repo), *skill_args]) != 0:
            raise ValueError("atm-bd-orchestration: the skills were not installed; fix the error above and retry")
        return commands

    def cron(self, ctx: PhaseContext) -> list[AtmCommand]:
        """One headless tick of the orchestration monitor; it acts itself, so it returns no command for the core."""
        if self._monitor("cron", ctx) != 0:
            raise ValueError("atm-bd-orchestration: the cron tick failed; fix the error above and retry")
        return []

    def console(self, ctx: PhaseContext) -> int:
        return self._monitor("console", ctx)

    @staticmethod
    def _monitor(command: str, ctx: PhaseContext) -> int:
        from .cli import main

        phase = ["--phase", ctx.config.phase] if ctx.config else []  # the monitor picks the open phase when none
        return main([command, *phase, *ctx.argv])
