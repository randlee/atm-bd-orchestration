# atm-bd-orchestration

atm-bd-orchestration website: https://randlee.github.io/atm-bd-orchestration/

ATM + Beads orchestration skill pack, published as a Claude Code plugin
marketplace and as a synaptic-canvas style package for `sc-install`
(`.claude`, `.codex` and `.cursor` targets).

```
.claude-plugin/marketplace.json          the marketplace manifest
plugins/
  atm-bd-orchestration/                  one package: skills + agents + the atm-bd profile
    .claude-plugin/plugin.json           Claude Code plugin manifest
    manifest.yaml                        package manifest (artifacts, requires)
    atm_bd_profile.py                    the atm-bd profile: `atm-bd install` copies assets/ and the starter config
    config/config.yaml                   the starter repository configuration
    conftest.py                          test path setup
    skills/{atm-beads,atm-bd-orchestration,qa-report,sprint-report,sprint-review}/
    agents/{dev-sanity,sc-sanity-llm,sc-sanity-jev}.md
    tests/                               package consistency and profile tests
.github/workflows/tests.yml              the package tests on ubuntu and macos
```

## Use it

Claude Code marketplace:

```
/plugin marketplace add randlee/atm-bd-orchestration
/plugin install atm-bd-orchestration@atm-bd-orchestration
```

Then install the package into the repository where the agents run, because the
skills execute repository-relative scripts and dispatch templates:

```bash
uv tool install atm-bd --with atm-bd-orchestration
atm-bd install atm-bd-orchestration          # from the repository root
```

atm-bd copies the skills and agents; the profile copies the starter
`.atm-bd/atm-bd-orchestration/config.yaml` when the repository has none and
prints the keys to fill in. Roles come from the ATM roster.
Variables and requirements: [plugins/atm-bd-orchestration/README.md](plugins/atm-bd-orchestration/README.md).

synaptic-canvas will reference this repository's package with a `git-subdir`
marketplace entry and list it in its `sc-install` registry at release time;
nothing is copied.

## Develop

Use `atm-bd console --phase <x>` for the dashboard and `atm-bd cron --phase <x>`
for a single orchestration tick.

Console logging, delivery outcomes, and retention/rotation procedures are
documented in [plugins/atm-bd-orchestration/atm_bd_console/README.md](plugins/atm-bd-orchestration/atm_bd_console/README.md).

Validation scope: `just lint` runs Ruff over the console source and tests,
but Pyright checks console production source only, not tests. Commands and the
scope of the CI gate are in the console README's Development validation section.

```bash
cd plugins/atm-bd-orchestration
uv run --with pytest --with pydantic --with pyyaml python -m pytest -q
python3 tests/gen_manifest.py   # after adding or removing a skill or agent file
```

No repository- or team-specific string may appear in `skills/` or `agents/`;
`tests/test_package.py` fails on the known ones. A value that differs per
repository becomes a key in `.atm-bd/atm-bd-orchestration/config.yaml`, never an edit.

The scripts run on Python 3.11: sc-compose 1.7.0 ships cp311 wheels only. [CPython 3.14 wheel request](https://github.com/randlee/sc-compose/issues/819).
