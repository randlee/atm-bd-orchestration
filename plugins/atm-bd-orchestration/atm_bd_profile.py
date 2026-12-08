"""The atm-bd profile for atm-bd-orchestration: `atm-bd install` runs install.py exactly as it runs on its own."""

from __future__ import annotations

from atm_bd.profile import AtmCommand, CoreProfile, PhaseContext


class InstallFailed(RuntimeError):
    """install.py refused; its own message is already on stderr."""


class PhaseProfile(CoreProfile):
    """Install with install.py; the phase lifecycle is the framework's default."""

    def install(self, ctx: PhaseContext) -> list[AtmCommand]:
        from . import install  # install.py, copied unchanged; a --dest in ctx.argv wins over the repo

        if install.main(["--dest", str(ctx.beads_repo), *ctx.argv]):
            raise InstallFailed(f"install.py refused; fix what it names, then rerun `atm-bd install {ctx.profile}`.")
        return []
