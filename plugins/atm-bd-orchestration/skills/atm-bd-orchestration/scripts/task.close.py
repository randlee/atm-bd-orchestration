#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["atm-bd>=0.25.2", "pydantic>=2", "pyyaml", "sc-compose>=1.9.0", "sc-composer-beads>=1.9.0"]
# ///
"""The task.close hook `atm-bd start` registers (atm_bd.profile.CoreProfile.start): the sanity close hook with
its settings read from the repository configuration instead of `atm hook register --custom`.

task_prefix is `<bead_prefix>-<phase>-` and sanity_agents is `[dev_sanity_member]`
(.atm-bd/atm-bd-orchestration/config.yaml). A `custom` object in the envelope still wins, key by key.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import repo_config  # noqa: E402

TIMEOUT_MS = 2500  # atm hook register requires exactly one integer TIMEOUT_MS
import sanity_task_close_hook  # noqa: E402


def with_config_custom(envelope: dict, root: Path | None = None) -> dict:
    """`envelope` with its custom settings filled from the repository configuration of `root` (default: cwd)."""
    if envelope.get("hook") != "task.close":
        return envelope
    config = repo_config.load(Path.cwd() if root is None else root)
    derived = {"task_prefix": f"{config['bead_prefix']}-{envelope['phase']}-",
               "sanity_agents": [config["dev_sanity_member"]]}
    return {**envelope, "custom": {**derived, **(envelope.get("custom") or {})}}


if __name__ == "__main__":
    raise SystemExit(sanity_task_close_hook.main(sys.argv, with_config_custom, "task.close.py"))
