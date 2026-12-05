"""Profile-neutral monitor contract and adapter for the existing console runner."""
from __future__ import annotations

import enum
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol

if TYPE_CHECKING:
    from .result import Error

from .closed_cache import ClosedBeads
from .state import StateStore
from .step_result import StepResult
from .types import Config, State


class Exit(enum.IntEnum):
    OK = 0
    UNAVAILABLE = 2
    CONFIG = 3


@dataclass(frozen=True)
class MonitorArgs:
    command: Literal["queues", "snapshot", "cron", "console", "show"]
    phase: str | None = None
    root: str | None = None
    all: bool = False
    stack: bool = False
    json: bool = False
    min_age: int = 10
    state_file: str | None = None
    md_table: bool = False
    github: Literal["graphql", "rest", "off"] | None = None
    interval: int | None = None
    github_poll_interval: int | None = None
    github_quota_threshold: int | None = None
    dry_run: bool = False
    no_fetch: bool = False


class PhaseMonitor(Protocol):
    def queues(self, args: MonitorArgs) -> Exit: ...
    def snapshot(self, args: MonitorArgs) -> Exit: ...
    def step(self, config: Config, state: State, force_github: bool, store: StateStore,
             cache: ClosedBeads | None = None) -> StepResult: ...
    def cron(self, args: MonitorArgs) -> Exit: ...


@dataclass(frozen=True)
class Route:
    """The selected monitor and everything the CLI needs to launch it."""
    monitor: PhaseMonitor
    config: object
    root_id: str
    step: Callable[..., StepResult]
    launch: Callable[[Error | None], int]


class TodayMonitor:
    """Delegate legacy behavior to the existing command and runner implementations."""

    def __init__(self, command: Callable[[MonitorArgs], int], step: Callable[..., StepResult]):
        self._command = command
        self.step = step

    def queues(self, args: MonitorArgs) -> Exit:
        return self._delegate(args)

    def snapshot(self, args: MonitorArgs) -> Exit:
        return self._delegate(args)

    def cron(self, args: MonitorArgs) -> Exit:
        return self._delegate(args)

    def _delegate(self, args: MonitorArgs) -> Exit:
        return Exit(self._command(args))


def route(repo_root, args, command, step):
    """Select once from the phase file; old phases retain the existing runner."""
    from . import atm_bd

    phase = args.phase

    def today():
        from . import config as config_source
        from .result import Ok
        selected = TodayMonitor(command, step)
        root_id = f"atm-phase-{phase}"
        if phase is None or args.command in ("queues", "show"):
            return Route(selected, None, root_id, selected.step, lambda _startup_error: command(args))
        cadence = config_source.CRON_CADENCE_S if args.interval is None and args.command == "cron" else args.interval
        loaded = config_source.load_config(repo_root, phase, github=args.github, interval_s=cadence,
                                           github_poll_interval_s=args.github_poll_interval,
                                           github_quota_threshold=args.github_quota_threshold,
                                           dry_run=args.dry_run or args.command == "snapshot" or args.md_table,
                                           no_fetch=args.no_fetch)
        config = loaded.value if isinstance(loaded, Ok) else loaded
        return Route(selected, config, root_id, selected.step, lambda _startup_error: command(args))

    if phase is None:
        return today()
    if not atm_bd.PHASE_ID.fullmatch(phase):
        return today()
    return today()


def default_open_phase(repo_root: Path) -> tuple[str | None, str | None]:
    """Choose the newest configured phase whose root bead remains open."""
    from . import beads_source
    from .result import Err
    from .types import SprintState

    paths = sorted((repo_root / ".atm-bd").glob("phase-*.toml"), key=lambda path: path.stat().st_mtime_ns, reverse=True)
    if not paths:
        return None, "not_found: .atm-bd/phase-*.toml; create a phase file or pass --phase <id>"
    candidates = []
    for path in paths:
        phase = path.stem.removeprefix("phase-")
        try:
            with path.open("rb") as source:
                values = tomllib.load(source)
        except (OSError, UnicodeError, tomllib.TOMLDecodeError) as error:
            return None, f"config_invalid: {path}: {error}; repair the phase file or pass --phase <id>"
        plugin = values.get("plugin") if isinstance(values, dict) else None
        root_id = plugin.get("root") if isinstance(plugin, dict) else None
        if not isinstance(root_id, str) or not root_id:
            return None, f"config_invalid: {path}: missing plugin.root; set root under [plugin] in {path}"
        shown = beads_source.show((root_id,))
        if isinstance(shown, Err):
            return None, f"phase {phase} root {root_id} could not be read: {shown.error.fix}"
        if shown.value and shown.value[0].status != SprintState.CLOSED:
            candidates.append((path.stat().st_mtime_ns, phase))
    if candidates:
        return max(candidates)[1], None
    roots = []
    for path in paths:
        with path.open("rb") as source:
            values = tomllib.load(source)
        roots.append(f"{path.name} (root {values['plugin']['root']})")
    return None, "no open phase roots; all configured phases are closed: " + ", ".join(roots) + "; pass --phase <id> after opening a phase"

