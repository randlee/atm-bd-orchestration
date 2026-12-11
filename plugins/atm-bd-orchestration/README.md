# atm-bd-orchestration

Bead-driven phase orchestration for ATM agent teams, as one installable package.
For a plain-language walkthrough, see
[Getting going with atm-bd](../../docs/getting-started.md).


| Skill / agent | What it is |
| --- | --- |
| `skills/atm-beads` | the phase plan as a beads graph: plan templates, `validate-plan`, the pydantic bead schemas, `resolve-role`, the plan contract, the sprint index scripts |
| `skills/atm-bd-orchestration` | dispatch, dev-sanity, QA and stack landing driven by `bd ready`: assignment gates, dispatch and close templates, the `quality-mgr` role sheet, sanity run history, the phase-end post-mortem (with JEV screening) |
| `skills/sprint-report`, `skills/sprint-review` | sprint status tables and dependency DAGs from live beads; the sprint review command |
| `skills/prompt-rewrite-judge` | rewrite prompt text with fresh subagents and have Jev judge each rewrite for dropped, changed or unclear requirements (`scripts/judge.py`) |
| `skills/qa-report` | `/qa-report`: the two QA metrics logs quality-mgr appends under `.sc/qa-log/` (per-round events and cumulative phase stats), read-only |
| `agents/dev-sanity.md` | the single dev-sanity teammate: the whole dev-sanity role in one agent prompt |
| `agents/sc-sanity-llm.md`, `agents/sc-sanity-jev.md` | the per-deliverable LLM and Jev (typesafe.ai) subagents dev-sanity spawns |
| `agents/parallax.md` | optional work-orchestrator teammate: runs the lead's routine orchestration; the lead keeps `bv`, monitoring and rulings |
| `skills/atm-bd-orchestration/scripts/jev_client.py` | the Jev transport |

The skills run repository-relative scripts (`.claude/skills/<skill>/scripts/...`)
and dispatch templates that ATM agents execute inside the consuming repository,
so the package is installed **into a repository's `.claude/`, `.codex/` and
`.cursor/` directories**, not used from the plugin cache. Marketplace and plugin
manifests exist so Claude Code can discover it; `atm-bd install` puts it to work.

## Install

```bash
uv tool install atm-bd --with atm-bd-orchestration
atm-bd install atm-bd-orchestration          # from the repository root
```

atm-bd copies the skills and agents and records them in `.atm-bd/installed.toml`.
The profile then copies the starter `.atm-bd/atm-bd-orchestration/config.yaml`
when the repository has none, and prints the keys to fill in
(`test_command`, `lint_command`, `policy_path`, `reviewers_round1`). A config
already in the repository is never overwritten.

Requirements in the consuming repository:

- `.beads/metadata.json` showing `"dolt_mode": "server"` (validate-plan needs
  `bd doctor --json`, which only server mode provides);
- one ATM roster member per role, bound with
  `atm teams update-member <name> --agent-type <role>` (sanity, qa, architect);
- a git `origin` remote (`owner/name`);
- `uv`, `sc-compose`, `atm`, `bd`, `jq` and `git` on PATH. No `python3` on PATH
  is consulted: every script starts with `#!/usr/bin/env -S uv run --script` and
  PEP 723 inline metadata, so `uv` gives each run Python 3.11 with pydantic,
  PyYAML and the sc-compose wheel.
- `gh` and `gh-stack` for lead-only stacked-PR work.

Jev sanity checks and post-mortem screening also need `TYPESAFE_API_KEY` in the
agent's environment at run time; without it `.claude/skills/atm-bd-orchestration/scripts/jev_client.py --startup --phase <x>`
reports `SANITY.JEV_UNAVAILABLE` and dev-sanity records every JEV slot as
unavailable (the LLM subagent still runs and selection takes its replies).
Jev announcements use `--announce --phase <x>` and resolve the fallback lead
from that phase's tracked settings; `--lead` is not an announcement input.
Before a phase task exists, a synthetic `--startup` probe may omit `--phase`
and cannot announce its result.

## Phase cron

The `atm-bd cron` command runs one tick and exits. It shares the
`runner.step` path with the app. The documented invocation is:

```sh
atm-bd cron --phase bh
```

Create the log directory with `mkdir -p /Users/randlee/Library/Logs`, then
install this crontab entry to run every 15 minutes on the ATM development host.
It uses absolute repository, executable, PATH, and log paths; a launch or CLI
failure is written to the same log and keeps a nonzero exit status.

```cron
*/15 * * * * /bin/bash -lc 'cd /Users/randlee/github/atm-bd-orchestration || { echo "cannot enter orchestration repo" >&2; exit 72; }; export PATH="/Users/randlee/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"; /Users/randlee/.local/bin/atm-bd cron --phase bh; rc=$?; if [ "$rc" -ne 0 ]; then echo "atm-bd phase bh failed with exit $rc" >&2; fi; exit "$rc"' >> /Users/randlee/Library/Logs/atm-bd-phase-bh.log 2>&1
```

For Hermes cron, create this script under `~/.hermes/scripts/`. It changes to
the orchestration repo, sets a cron-safe PATH, checks the executable, and
propagates any launch or CLI failure. With `--deliver local`, Hermes stores
stdout and stderr under `~/.hermes/cron/output/<job-id>/<timestamp>.md` and
records a nonzero run as a failure.

```sh
mkdir -p ~/.hermes/scripts
cat > ~/.hermes/scripts/atm-bd-bh.sh <<'EOF'
#!/usr/bin/env bash
set -u
repo=/Users/randlee/github/atm-bd-orchestration
console=/Users/randlee/.local/bin/atm-bd
export PATH=/Users/randlee/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
if ! cd "$repo"; then
  printf 'atm-bd cron: cannot enter %s\n' "$repo" >&2
  exit 72
fi
if [ ! -x "$console" ]; then
  printf 'atm-bd cron: executable missing: %s\n' "$console" >&2
  exit 127
fi
"$console" cron --phase bh
rc=$?
if [ "$rc" -ne 0 ]; then
  printf 'atm-bd cron: command failed with exit %s\n' "$rc" >&2
fi
exit "$rc"
EOF
chmod 700 ~/.hermes/scripts/atm-bd-bh.sh
hermes cron create "*/15 * * * *" --no-agent --script atm-bd-bh.sh --deliver local --name "atm-bd phase-bh"
```

The examples use `/Users/randlee`; adjust those paths for the host where the
cron runs. The lead comes from `.atm-bd/phase-bh.toml`. Disable either cron
while that phase is paused or complete.

## Configuration

Skills read `.atm-bd/atm-bd-orchestration/config.yaml` at run time
(`skills/atm-beads/scripts/repo_config.py`); only `max_sanity_rounds`
(default 5) and `gate_timeout_s` (default 180) are optional.

When the file does not set them, `bead_prefix` (`bd config get issue_prefix`),
`dev_sanity_member` and `qa_member` (the one roster member whose agent type is
`sanity` or `qa`), `worktree_base` (`../<repo>-worktrees`) and
`integration_branch_pattern` (`integrate/phase-{phase}`) are read at run time.

| Variable | Example |
| --- | --- |
| `test_command` | `just test` |
| `lint_command` | `just lint` |
| `plans_dir` | `docs/plans` |
| `requirements_globs` (list) | `[docs/requirements.md]` |
| `adr_globs` (list) | `["docs/adr/*.md"]` |
| `policy_path` | `.claude/project/quality-policy.md` |
| `reviewers_round1` (list) | `[req-qa, arch-qa]` |
| `max_sanity_rounds` (optional, default 5) | `5` |
| `gate_timeout_s` (optional, default 180) | `300` |

`gate_timeout_s` is the seconds each gate and close-hook command may take; the
`ATM_BD_GATE_TIMEOUT_S` environment variable, when set, overrides it, and
validate-plan keeps a floor of 300.

No file carries install-time placeholders: prompts read repository values
from the configuration at run time, and examples use fixed sample values
(`demo`, `example/demo`). Every file, including every `*.j2` dispatch
template, is copied byte for byte. `sc-sanity-jev` and `post_mortem_jev.py` call
the Jev transport at `.claude/skills/atm-bd-orchestration/scripts/jev_client.py`.

### Phase settings

Each tracked `.atm-bd/phase-<x>.toml` owns its nonempty `lead` and mandatory
`[templates]` table: `dev`, `fix`, `sanity`, `qa`, `plan_review`,
and `review`. Paths must name existing repository-relative files inside
`.claude/skills/atm-bd-orchestration/templates/`. Runtime readers report missing
settings and dangling paths; they never fall back to the generated YAML,
registry roles, environment identity, or default templates.

Before validating or pouring a new phase, run
`.claude/skills/atm-beads/scripts/phase-config init --phase <x> --lead <appointed-lead>`.
It needs `.atm-bd/atm-bd-orchestration/config.yaml` first. It
writes the lead, the six standard template paths and repository-derived
plan/root/branch values, refusing to overwrite an existing phase. It does not
create the plan JSONL or `.atm.toml`. See
[`planning.md`](skills/atm-beads/resources/planning.md#phase-definition-plan-file-and-phase-file)
for the complete file and purpose mapping. Update `lead` there for a handoff.

A repository YAML `lead` is refused: set `lead` and all six template entries in
each active phase file. The ANC-057 round-cap escalation goes to the phase lead.

## Tests

```bash
cd plugins/atm-bd-orchestration
uv run --with pytest --with pydantic --with pyyaml python -m pytest -q
uv run --project ../../apps/atm-bd-console python tests/gen_manifest.py --check   # manifest.yaml artifacts are generated
```

`conftest.py` sets the import path and keeps pytest out of `skills/` and
`agents/`: `tests/test_skill_suites.py` copies the skills into a throwaway
repository (bead prefix `myp`) and runs the skills' own suites there, because
they resolve paths from the repository layout. One upstream test that reads the
source repository's own phase-d plan is deselected. `tests/test_atm_bd_profile.py`
runs `atm-bd install` and is skipped without the atm-bd framework. CI
(`.github/workflows/tests.yml`) runs all of them on ubuntu and macos.

## Provenance

Sources: sc-observability `develop` at f2ebe1bc plus open PR #933 at 07ad4d26
(`fix/jev-post-mortem-workflow`, the JEV post-mortem role and context workflow)
and open PR #966 at 05367233 (`fix/dev-sanity-triage`, dev-sanity selection, with
#967's filing-reviewer-only fix verification merged in),
with every repository- and team-specific string replaced by an install-time value
or a neutral example. Recheck the JEV files if #933 changes before it merges.
See `CHANGELOG.md`.

## Package-only changes pending upstream

Changes below are not yet in the upstream source. The next sync keeps each one
until upstream carries it, then drops it from this list.

- Upstream PR #936 at d566149d (unmerged), applied ahead of its merge
  (issue #8): `skills/atm-beads/templates/sprint-bead.json.j2` (required
  `difficulty` rendered into `metadata`, `stage:sprint` label) and
  `skills/atm-beads/examples/sprint-bead-vars-d-{4,5}.json` (`difficulty`).
  The package's version 0.3.1 also drops `assignee`.
- Fix verification is upstream for QA (sc-observability 18d7158f) and for plan
  review (PR #967, carried by #966 at 05367233): a fix is verified only by its
  filing reviewer, locked to the original finding, with no req-qa/arch-qa
  re-run, no ceremony screen and no new findings. Still package-only:
  - Plan finding lines name their filing reviewer,
    `<bead> <severity> <reviewer> <field>: ...` (`validate-plan` for step b):
    `skills/atm-bd-orchestration/templates/plan-review-template.xml.j2` step e,
    the plan-review bullets of `roles/quality-mgr.md`, and the reviewer column
    in `examples/plan-review-*-vars.json`.
  - `skills/atm-bd-orchestration/templates/plan-scope-reviewer-assignment.json.j2`
    (1.1.1, ported from atm-core 2676a514): `round_index` above 1 refuses to
    render without the reviewer's own ids (`FIX_ROUND_SCOPE_LOCK_REQUIRED`);
    `findings_scope_locked` flag; `plan-review-template.xml.j2` step c passes it
    `round_index` and those ids.
  - `skills/atm-bd-orchestration/scripts/fix-round-scope` (`owned`, `check`,
    `filter`; `check --dispatch`, and `--plan` for carried plan finding lines) and
    `scripts/tests/test_fix_round_scope.py`: the dispatch set of a fix
    verification is exactly the carried findings' filing reviewers, and their
    results reduce to dispositions on their own ids; `qa-template.xml.j2` step
    d and `plan-review-template.xml.j2` step c run it.
  - `skills/atm-bd-orchestration/templates/ruthless-boundary-qa-assignment.json.j2`
    (2.1.0): required `qa_round`; trimmed-scope `locked` flag; refuses
    `qa_round` above 1 without own ids.
  - `skills/atm-bd-orchestration/examples/ruthless-boundary-qa-assignment-vars.json`:
    `"qa_round": 2`.

The installer accepts Python 3.11 or newer when its interpreter can import pydantic, PyYAML and the same sc-compose wheel version as the CLI; if that probe fails, reinstall with `uv tool install --upgrade atm-bd`. Installed scripts still use Python 3.11 from their inline metadata. Internal `atm` and `bd` calls use the phase team, lead and code checkout plus repository `tool_identity` configuration; the caller's environment identifies the caller and never selects those settings.
