"""Phase settings and installed assignment files for cross-skill tests."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

TEMPLATE_DIRECTORY = Path(".claude/skills/atm-bd-orchestration/templates")
TEMPLATE_NAMES = {
    "dev": "dev-template.xml.j2",
    "fix": "fix-assignment.xml.j2",
    "sanity": "dev-sanity-template.xml.j2",
    "qa": "qa-template.xml.j2",
    "plan_review": "plan-review-template.xml.j2",
    "review": "review-template.xml.j2",
}


def run_subprocess(argv, *, on_timeout=None, **kwargs):
    try:
        return subprocess.run(argv, timeout=60, **kwargs)
    except subprocess.TimeoutExpired as error:
        diagnostic = on_timeout() if on_timeout else ""
        raise AssertionError(f"{argv!r} timed out; stdout: {error.stdout!r}; stderr: {error.stderr!r}{diagnostic}") from error


def phase_data(phase="t", prefix="x", plans_dir="plans", lead="phase-lead"):
    return {
        "plan": f"{plans_dir}/phase-{phase}.jsonl",
        "root": f"{prefix}-phase-{phase}",
        "integration_branch": f"integrate/phase-{phase}",
        "lead": lead,
        "templates": {key: str(TEMPLATE_DIRECTORY / name) for key, name in TEMPLATE_NAMES.items()},
        "team": "test-team",
    }


PROFILE = "atm_bd_console.profile:Profile"
CORE_NAMES = {"lead": "phase-lead", "code_checkout": "external_repo"}
PLUGIN_NAMES = ("plan", "root")


def phase_file_data(data, phase=None):
    """The atm-bd phase file table for `data`, which is keyed as load_phase_config returns it."""
    if phase is None:
        phase = str(data.get("root") or "").rpartition("-phase-")[2] or "t"
    plugin = {"profile": PROFILE, **{key: data[key] for key in (*PLUGIN_NAMES, "templates") if key in data}}
    return {"phase": phase, **{CORE_NAMES.get(key, key): value for key, value in data.items() if key not in plugin},
            "plugin": plugin}


def phase_toml(data, phase=None):
    def table(values):
        return "".join(f"{key} = {json.dumps(value)}\n" for key, value in values.items() if not isinstance(value, dict))

    file_data = phase_file_data(data, phase)
    text = f"{table(file_data)}\n[plugin]\n{table(file_data['plugin'])}"
    if "templates" in data:
        text += f"\n[plugin.templates]\n{table(data['templates'])}"
    return text


def install_templates(repo):
    source = Path(__file__).resolve().parents[2] / "atm-bd-orchestration/templates"
    target = Path(repo) / TEMPLATE_DIRECTORY
    shutil.copytree(source, target, dirs_exist_ok=True)


def write_phase(repo, phase="t", prefix="x", plans_dir="plans", lead="phase-lead"):
    install_templates(repo)
    path = Path(repo) / ".atm-bd" / f"phase-{phase}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(phase_toml(phase_data(phase, prefix, plans_dir, lead)), encoding="utf-8")
    return path
