"""repo_config.load() and the run-time values sprint_index_common takes from it."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from phase_fixtures import run_subprocess

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import repo_config  # noqa: E402
import sprint_index_common  # noqa: E402


def make_repo(base: Path, config: str | None) -> Path:
    repo = base / "repo"
    run_subprocess(["git", "init", "-q", str(repo)], check=True)
    if config is not None:
        path = repo / repo_config.RELATIVE_PATH
        path.parent.mkdir(parents=True)
        path.write_text(config)
    return repo


class LoadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_load_returns_the_file_as_a_dict(self):
        repo = make_repo(self.base, "bead_prefix: myp\nreviewers_round1: [a, b]\n")
        config = repo_config.load(repo)
        self.assertIsInstance(config, dict)
        self.assertEqual(config["bead_prefix"], "myp")
        self.assertEqual(config["reviewers_round1"], ["a", "b"])

    def test_missing_key_is_a_named_error(self):
        repo = make_repo(self.base, "bead_prefix: myp\n")
        with self.assertRaises(repo_config.ConfigKeyMissing) as caught:
            repo_config.load(repo)["plans_dir"]
        self.assertIn("'plans_dir'", str(caught.exception))
        self.assertIn(str(repo_config.RELATIVE_PATH), str(caught.exception))

    def test_missing_file_is_a_named_error(self):
        repo = make_repo(self.base, None)
        with self.assertRaises(repo_config.ConfigNotFound) as caught:
            repo_config.load(repo)
        self.assertIn(str(repo_config.RELATIVE_PATH), str(caught.exception))

    def test_shared_file_values_are_read_with_the_profile_file(self):
        repo = make_repo(self.base, "bead_prefix: myp\n")
        (repo / repo_config.SHARED_PATH).write_text("repo_url: https://example.invalid/r\n")
        config = repo_config.load(repo)
        self.assertEqual((config["bead_prefix"], config["repo_url"]), ("myp", "https://example.invalid/r"))

    def test_a_key_in_both_files_is_an_error_not_an_override(self):
        repo = make_repo(self.base, "bead_prefix: myp\n")
        (repo / repo_config.SHARED_PATH).write_text("bead_prefix: other\n")
        with self.assertRaisesRegex(repo_config.ConfigError, "both set bead_prefix"):
            repo_config.load(repo)

    def test_non_mapping_is_rejected(self):
        repo = make_repo(self.base, "- a\n- b\n")
        with self.assertRaises(repo_config.ConfigError):
            repo_config.load(repo)

    def test_cli_get_prints_scalars_plainly_and_lists_as_json(self):
        repo = make_repo(self.base, "dev_sanity_member: my-sanity\nreviewers_round1: [req-x, arch-x]\n")
        run = lambda *a: run_subprocess([sys.executable, str(SCRIPTS / "repo_config.py"), *a], cwd=repo,
                                        capture_output=True, text=True)
        self.assertEqual(run("get", "dev_sanity_member").stdout, "my-sanity\n")
        self.assertEqual(json.loads(run("get", "reviewers_round1").stdout), ["req-x", "arch-x"])
        missing = run("get", "test_command")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("required key 'test_command' is missing", missing.stderr)

    def test_repository_lead_is_rejected_with_phase_migration(self):
        repo = make_repo(self.base, "lead: stale-lead\n")
        with self.assertRaisesRegex(repo_config.ConfigError, r"lead belongs in .atm-bd/phase-<x>.toml"):
            repo_config.load(repo)


class RunTimeValuesTests(unittest.TestCase):
    """sprint_index_common needs no install-time rendering: prefix and plan directory are read at run time."""

    PLAN = '{"sprint": "x-1"}\n{"sprint": "x-2", "depends_on": ["x-1"]}\n'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = make_repo(Path(self.tmp.name), "bead_prefix: cfgp\nplans_dir: work/plans\n")
        self.plan = self.repo / "work/plans/phase-x.jsonl"
        self.plan.parent.mkdir(parents=True)
        self.plan.write_text(self.PLAN)

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_root_id_supplies_the_prefix(self):
        index = sprint_index_common.load_phase_plan(self.plan, "rootp-phase-x")
        self.assertEqual(index["root_bead_id"], "rootp-phase-x")
        self.assertEqual([r["sprint_bead_id"] for r in index["sprints"]], ["rootp-x-1", "rootp-x-2"])

    def test_without_a_root_the_configured_prefix_is_used(self):
        index = sprint_index_common.load_phase_plan(self.plan)
        self.assertEqual(index["root_bead_id"], "cfgp-phase-x")
        self.assertEqual([r["dev_bead_id"] for r in index["sprints"]], ["cfgp-x-1.group-dev", "cfgp-x-2.group-dev"])

    def test_a_root_id_that_is_not_a_phase_root_is_rejected(self):
        with self.assertRaises(RuntimeError):
            sprint_index_common.load_phase_plan(self.plan, "not-a-root")

    def test_phase_path_uses_the_configured_plans_dir(self):
        self.assertEqual(sprint_index_common.phase_path(self.repo, "x"), self.plan)

    def test_the_source_needs_no_install_rendering(self):
        self.assertNotIn("{{", (SCRIPTS / "sprint_index_common.py").read_text())


class DiscoveryTests(unittest.TestCase):
    """Discovered keys: read at run time when the file does not set them (found, missing, doubled)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = make_repo(Path(self.tmp.name), "plans_dir: docs/plans\n")
        self.outputs: dict[str, str] = {}
        self.calls: list[list[str]] = []
        original = repo_config._output

        def output(argv, root):
            self.calls.append(argv)
            if argv[0] not in self.outputs:
                raise repo_config.DiscoveryError(f"`{argv[0]}` failed")
            return self.outputs[argv[0]]

        repo_config._output = output
        self.addCleanup(setattr, repo_config, "_output", original)

    def tearDown(self):
        self.tmp.cleanup()

    def members(self, *rows):
        self.outputs["atm"] = json.dumps({"team": "t", "members": [
            {"name": name, "alias": name, "agent_type": role} for name, role in rows]})

    def test_bead_prefix_found(self):
        self.outputs["bd"] = "demo\n"
        self.assertEqual(repo_config.load(self.repo)["bead_prefix"], "demo")

    def test_bead_prefix_missing(self):
        self.outputs["bd"] = "\n"
        with self.assertRaisesRegex(repo_config.DiscoveryError, "bead_prefix: .*issue_prefix"):
            repo_config.load(self.repo)["bead_prefix"]

    def test_bead_prefix_unreadable(self):
        with self.assertRaises(repo_config.DiscoveryError):
            repo_config.load(self.repo)["bead_prefix"]

    def test_role_members_found(self):
        self.members(("lead-1", "lead"), ("s-1", "sanity"), ("q-1", "qa"), ("d-1", "dev"))
        config = repo_config.load(self.repo)
        self.assertEqual((config["dev_sanity_member"], config.get("qa_member")), ("s-1", "q-1"))

    def test_role_member_missing_names_the_role(self):
        self.members(("d-1", "dev"))
        for key, role in (("dev_sanity_member", "sanity"), ("qa_member", "qa")):
            with self.assertRaisesRegex(repo_config.DiscoveryError, f"{key}: no roster member bound to role `{role}`"):
                repo_config.load(self.repo)[key]

    def test_role_member_doubled_names_both(self):
        self.members(("s-1", "sanity"), ("s-2", "sanity"), ("q-1", "qa"), ("q-2", "qa"))
        for key, names in (("dev_sanity_member", "s-1, s-2"), ("qa_member", "q-1, q-2")):
            with self.assertRaisesRegex(repo_config.DiscoveryError, f"2 roster members \\({names}\\)"):
                repo_config.load(self.repo)[key]

    def test_worktree_base_and_branch_pattern_found(self):
        config = repo_config.load(self.repo)
        self.assertEqual(config["worktree_base"], "../repo-worktrees")
        self.assertEqual(config["integration_branch_pattern"], "integrate/phase-{phase}")

    def test_a_file_value_wins_and_nothing_is_looked_up(self):
        (self.repo / repo_config.RELATIVE_PATH).write_text("bead_prefix: mine\nqa_member: q\n")
        config = repo_config.load(self.repo)
        self.assertEqual((config["bead_prefix"], config["qa_member"]), ("mine", "q"))
        self.assertEqual(self.calls, [])

    def test_lookups_run_only_on_use_and_once(self):
        self.outputs["bd"] = "demo\n"
        config = repo_config.load(self.repo)
        self.assertEqual(self.calls, [])
        self.assertEqual([config["bead_prefix"], config["bead_prefix"]], ["demo", "demo"])
        self.assertEqual(self.calls, [["bd", "config", "get", "issue_prefix"]])

    def test_json_resolves_every_discovered_key(self):
        self.outputs["bd"] = "demo\n"
        self.members(("s-1", "sanity"), ("q-1", "qa"))
        resolved = repo_config.load(self.repo).resolved()
        self.assertTrue(repo_config.DISCOVERED <= set(resolved))


if __name__ == "__main__":
    unittest.main()
