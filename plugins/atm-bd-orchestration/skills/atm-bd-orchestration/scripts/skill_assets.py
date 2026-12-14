"""Where this skill's templates, formulas, references, schemas and examples are.

Installed (G7; ANC-025, ANC-146):
- templates/, formulas/ and roles/: one copy under `<repo>/.atm-bd/atm-bd-orchestration/<kind>/`;
- references/, schemas/, examples/: copied into each harness skill folder, beside `scripts/`.
In this package's source tree every kind sits beside `scripts/`.
"""
from __future__ import annotations

from pathlib import Path

HARNESS_DIRS = frozenset({".claude", ".codex", ".cursor"})
INSTALLED_ROOT = Path(".atm-bd/atm-bd-orchestration")
REPO_KINDS = frozenset({"templates", "formulas", "roles"})


def asset_dir(kind: str) -> Path:
    """The directory holding this skill's `kind` files (`templates`, `formulas`, `references`, ...)."""
    skill = Path(__file__).resolve().parents[1]
    harness = skill.parents[1]
    if harness.name in HARNESS_DIRS and kind in REPO_KINDS:
        return harness.parent / INSTALLED_ROOT / kind
    return skill / kind
