"""Where this skill's templates, formulas, references, schemas and examples are.

atm-bd 0.25.21 and later install them once, under `<repo>/.atm-bd/atm-bd-orchestration/<kind>/`, outside the harness
folders (ANC-025, ANC-146). In this package's source tree they sit beside `scripts/`.
"""
from __future__ import annotations

from pathlib import Path

HARNESS_DIRS = frozenset({".claude", ".codex", ".cursor"})
INSTALLED_ROOT = Path(".atm-bd/atm-bd-orchestration")


def asset_dir(kind: str) -> Path:
    """The directory holding this skill's `kind` files (`templates`, `formulas`, `references`, ...)."""
    skill = Path(__file__).resolve().parents[1]
    harness = skill.parents[1]
    if harness.name in HARNESS_DIRS:
        return harness.parent / INSTALLED_ROOT / kind
    return skill / kind
