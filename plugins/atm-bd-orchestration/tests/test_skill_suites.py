"""Run the skills' own test suites against a copy placed as `atm-bd install` places it.

The upstream suites resolve paths from the repository layout (`.claude/skills/...`,
`.claude/skills/atm-bd-orchestration/scripts/jev_client.py`), so they run inside a throwaway
repository with the skills under `.claude/skills` and a non-default bead prefix (`myp`).
Needs `sc-compose`; skipped (and says so) without it.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import atm_bd
import atm_bd.repo_config
from atm_bd import cli

import pytest

from subprocess_helpers import SUITE_TIMEOUT, run_command

PKG = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(shutil.which("sc-compose") is None, reason="sc-compose not on PATH; skill suites not run")

SUITES = (
    ".claude/skills/atm-bd-orchestration/scripts/tests",
    ".claude/skills/sprint-report/tests",
    ".claude/skills/prompt-rewrite-judge/scripts/tests",
)
CONFIG = """\
bead_prefix: myp
dev_sanity_member: my-sanity
qa_member: quality-mgr
integration_branch_pattern: integrate/phase-{phase}
test_command: just test
lint_command: just lint
plans_dir: docs/plans
requirements_globs: [docs/requirements.md, "docs/**/requirements.md"]
adr_globs: ["docs/adr/*.md"]
policy_path: .claude/project/quality-policy.md
reviewers_round1: [req-qa, arch-qa]
"""
UNSHIPPED = shutil.ignore_patterns("__pycache__", ".pytest_cache", "node_modules", ".sc-compose")


@pytest.fixture(scope="module")
def installed(tmp_path_factory):
    repo = tmp_path_factory.mktemp("suites") / "my-repo"
    run_command(["git", "init", "-q", str(repo)], check=True)
    run_command(["git", "-C", str(repo), "remote", "add", "origin", "git@github.com:owner/my-repo.git"], check=True)
    (repo / ".claude/project").mkdir(parents=True)  # without a quality policy atm-bd warns (ANC-128); write one so the install is clean
    (repo / ".claude/project/quality-policy.md").write_text("# Quality Policy\n", encoding="utf-8")
    with pytest.MonkeyPatch.context() as patch:  # atm-bd reads the bead prefix at install; no Beads here
        patch.setattr(atm_bd.repo_config, "_prefix", lambda repo: "myp")
        assert cli.main(["install", "atm-bd-orchestration", "--repo", str(repo)]) == 0
    for suite in SUITES:  # atm-bd does not install tests; place each suite where it runs
        shutil.copytree(PKG / "skills" / Path(suite).relative_to(".claude/skills"), repo / suite, ignore=UNSHIPPED)
    (repo / ".atm-bd/atm-bd-orchestration/config.yaml").write_text(CONFIG, encoding="utf-8")
    (repo / ".beads").mkdir()
    (repo / ".beads/metadata.json").write_text(json.dumps({"backend": "dolt", "dolt_mode": "server"}))
    run_command(["git", "-C", str(repo), "add", "-A"], check=True)
    run_command(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "install"], check=True)
    return repo


@pytest.mark.parametrize("suite", SUITES)
def test_installed_suite_passes(installed, suite):
    skill_dir = installed / suite
    scripts = skill_dir.parent if skill_dir.parent.name == "scripts" else skill_dir.parent / "scripts"
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join([str(scripts), str(scripts.parent)]),
        "ATM_BD_CONSOLE_SRC": str(PKG.parents[1] / "apps" / "atm-bd-console" / "src"),
    }
    proc = run_command([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", suite],
                       timeout=SUITE_TIMEOUT, cwd=installed, env=env, stderr=subprocess.STDOUT, text=True)
    assert proc.returncode == 0, proc.stdout[-16000:]   # room for the pour test's server log tails


def test_dev_bead_ids_take_the_installed_prefix(installed):
    """The sprint index derives dev bead ids with the repository's bead prefix, not the source repository's."""
    plan = installed / "docs/plans/phase-x.jsonl"
    plan.parent.mkdir(parents=True, exist_ok=True)
    plan.write_text('{"sprint": "x-1"}\n{"sprint": "x-2", "depends_on": ["x-1"]}\n')
    code = ("import json, sys; from pathlib import Path; sys.path.insert(0, '.claude/skills/atm-bd-orchestration/scripts');"
            "import sprint_index_common as c; print(json.dumps(c.load_phase_plan(Path(sys.argv[1]))))")
    out = run_command([sys.executable, "-c", code, str(plan)], cwd=installed, check=True, text=True).stdout
    index = json.loads(out)
    assert index["root_bead_id"] == "myp-phase-x"
    assert [row["sprint_bead_id"] for row in index["sprints"]] == ["myp-x-1", "myp-x-2"]
    assert index["sprints"][1]["depends_on_sanity_bead_ids"] == ["myp-x-1.group-sanity"]


@pytest.mark.parametrize("example", ("sprint-bead-vars-d-4.json", "sprint-bead-vars-d-5.json"))
def test_sprint_bead_template_renders_a_valid_sprint_bead(installed, example):
    """A strict render of the sprint-bead template is a valid SprintBead: a stage:sprint container with a numbered
    Deliverables list and its metadata (difficulty)."""
    templates = installed / ".atm-bd/atm-beads/templates"  # the kit's templates: .atm-bd (G7; ANC-025, ANC-146)
    examples = installed / ".claude/skills/atm-beads/examples"  # its examples: the harness skill folder
    sys.path.insert(0, str(installed / ".claude/skills/atm-bd-orchestration/scripts"))
    import sc_render
    bead = json.loads(sc_render.render(templates / "sprint-bead.json.j2",
                                       json.loads((examples / example).read_text())))
    import bead_schema
    assert bead_schema.problems(bead, bead_schema.SprintBead) == []
    assert "stage:sprint" in bead["labels"]
    # a container: not the dev task, and its only edge is to its parent (bead-groups adds the dev-bead edges)
    assert "stage:dev" not in bead["labels"]
    assert [d["type"] for d in bead["dependencies"]] == ["parent-child"]
