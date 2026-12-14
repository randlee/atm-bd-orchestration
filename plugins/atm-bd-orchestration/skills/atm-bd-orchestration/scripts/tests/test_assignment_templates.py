from pathlib import Path

from rendering import render
from skill_assets import asset_dir  # noqa: E402

ROOT = Path(__file__).parents[2]


def test_assignments_use_assigned_stack_and_sanity_notes():
    for name in ("dev-template", "fix-assignment", "qa-template"):
        result = render(asset_dir("templates") / f"{name}.xml.j2", asset_dir("examples") / f"{name}-vars.json")
        assert result.returncode == 0, result.stderr
        assert "sc-gh-stack-view" not in result.stdout
        if name != "qa-template":
            assert "sanity FAIL round <n> at <sha>:" in result.stdout
