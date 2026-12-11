"""Build identity visible to operators and bug reports."""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from . import __version__, git_source
from .log import create_console_logger, error_message
from .result import Err, Error


def identity() -> str:
    """The package version exposed by ``atm-bd --version``.

    A checkout's git provenance is shown only by ``display_identity``.
    """
    return __version__


def display_identity(root: Path | None = None) -> str:
    """The build line in the TUI (#254, #532): the package version, the same string as ``atm-bd --version``.

    An installed wheel shows exactly ``__version__``. A checkout adds ``+g<sha>[-dirty]`` from git at runtime, so
    the sha and the dirty marker stay visible exactly where a debug build is running.
    """
    checkout = _checkout_identity(root)
    return __version__ if checkout is None else checkout


def _checkout_identity(root: Path | None) -> str | None:
    """Git-derived identity when this package runs from its own checkout, else None."""
    root = root or Path(__file__).resolve().parents[3]
    toplevel = git_source._run(root, "rev-parse", "--show-toplevel")
    package = root / "plugins" / "atm-bd-orchestration" / "pyproject.toml"
    if isinstance(toplevel, Err) or Path(toplevel.value.stdout.strip()).resolve() != root.resolve() or not package.is_file():
        return None
    revision = git_source._run(root, "rev-parse", "--short", "HEAD")
    if isinstance(revision, Err):
        _log_failed_read(root, "rev-parse", revision.error)
        return f"{__version__}+unknown"
    dirty = git_source._run(root, "status", "--porcelain")
    if isinstance(dirty, Err):
        # A failed status read is not a clean tree: show it as unknown and log why.
        _log_failed_read(root, "status", dirty.error)
        dirty_marker = "-dirty?"
    else:
        dirty_marker = "-dirty" if dirty.value.stdout.strip() else ""
    return f"{__version__}+g{revision.value.stdout.strip()}{dirty_marker}"


def _log_failed_read(root: Path, source: str, error: Error) -> None:
    """Send the original git error (argv, code, stderr) to the console log; the display string carries only the marker."""
    logger = create_console_logger(root)
    if isinstance(logger, Err):
        return
    logger.value.event(
        "error", level="error", message=f"build identity git {source} failed: {error_message(asdict(error))}",
        source=f"build_identity.{source}", error=asdict(error),
    )
