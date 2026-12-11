"""The atm-bd profile for atm-bd-orchestration: the core install, plus the starter repository config."""

from __future__ import annotations

import os
import shutil
from argparse import Namespace
from pathlib import Path

from atm_bd.profile import AtmCommand, CoreProfile, PhaseContext
from atm_bd_types import Queues

STARTER = Path(__file__).parent / "config" / "config.yaml"
CONFIG = Path(".atm-bd/atm-bd-orchestration/config.yaml")
FILL_IN = ("test_command", "lint_command", "policy_path", "reviewers_round1")
IN_FLIGHT = ("in_flight", "task_bead_closed", "task_stalled", "claimed_no_task")
BLOCKED = ("not_ready",)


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

    def console(self, ctx: PhaseContext) -> int:
        """`atm-bd console --phase <x>`: the console TUI for the phase, run in the beads repository."""
        from atm_bd_console import cli

        os.chdir(ctx.beads_repo)
        return cli.main(["console", "--phase", _phase(ctx), *ctx.argv])

    def queues(self, ctx: PhaseContext) -> Queues:
        """`atm-bd queues --phase <x>`: the console's queue rows, grouped as atm-bd reports them."""
        from atm_bd_console import queues

        report = queues.build(Namespace(phase=_phase(ctx), root=None, stack=False), ctx.beads_repo)["queues"]
        ids = {key: [row["id"] for row in rows] for key, rows in report.items()}
        ready = [key for key, _label, _actor in queues.QUEUES if key not in IN_FLIGHT + BLOCKED]
        return Queues(
            ready=[bead for key in ready for bead in ids.get(key, [])],
            assigned=[],
            in_flight=[bead for key in IN_FLIGHT for bead in ids.get(key, [])],
            blocked=[bead for key in BLOCKED for bead in ids.get(key, [])],
            next_actions=[[label, actor, row["id"]] for key, label, actor in queues.QUEUES
                          if key not in IN_FLIGHT + BLOCKED for row in report.get(key, [])],
        )


def _phase(ctx: PhaseContext) -> str:
    if ctx.config is None:
        raise ValueError("this command needs a phase: pass --phase <x>")
    return ctx.config.phase
