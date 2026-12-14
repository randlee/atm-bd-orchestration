"""Where this skill's templates, formulas, references, schemas and examples are.

atm-bd 0.25.24 and later (G7, pinned profile versions; ANC-025, ANC-146 as amended by rp-3) install them by kind:
- formulas/ and roles/: one copy under `<repo>/.atm-bd/atm-bd-orchestration/<kind>/`;
- templates/: not installed; they stay in the profile wheel, found through the environment for the version
  SKILL.md selects;
- references/, schemas/, examples/: copied into each harness skill folder, beside `scripts/`.
In this package's source tree every kind sits beside `scripts/`.
"""
from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path

HARNESS_DIRS = frozenset({".claude", ".codex", ".cursor"})
PROFILE = "atm-bd-orchestration"
INSTALLED_ROOT = Path(".atm-bd") / PROFILE
REPO_KINDS = frozenset({"formulas", "roles"})


def wheel_skill(repo: Path, skill: str = PROFILE) -> Path:
    """`skill`'s folder inside the profile wheel that the repository's SKILL.md version selects."""
    helper = repo / ".claude/skills/atm-beads/scripts/profile-python.py"
    python = runpy.run_path(str(helper))["selected"](repo, PROFILE)
    found = subprocess.run(
        [str(python), "-c", "import atm_bd_orchestration as p, pathlib; print(pathlib.Path(p.__file__).parent)"],
        capture_output=True,
        text=True,
        check=False,
    )
    if found.returncode:
        raise ValueError(f"PROFILE_ENVIRONMENT_INVALID: {python}: {found.stderr.strip()}; run atm-bd install {PROFILE}")
    return Path(found.stdout.strip()) / "skills" / skill


def asset_dir(kind: str, skill: str = PROFILE) -> Path:
    """The directory holding `skill`'s `kind` files (`templates`, `formulas`, `references`, ...)."""
    here = Path(__file__).resolve().parents[2] / skill
    harness = here.parents[1]
    if harness.name not in HARNESS_DIRS:
        return here / kind
    if kind in REPO_KINDS:
        return harness.parent / INSTALLED_ROOT / kind
    if kind == "templates":
        return wheel_skill(harness.parent, skill) / kind
    return here / kind


if __name__ == "__main__":
    print(asset_dir(sys.argv[1] if len(sys.argv) > 1 else "templates"))
