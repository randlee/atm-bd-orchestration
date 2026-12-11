# atm-bd

`atm-bd` provides a terminal dashboard and single-tick cron runner for ATM and
Beads orchestration. It also bundles the orchestration skills for installation
into a repository.

New to the workflow? Start with
[Getting going with atm-bd](https://github.com/randlee/atm-bd-orchestration/blob/main/docs/getting-started.md).

## Development validation

From the repository root, `just lint` runs the console's lint and type gates.
Pyright checks only `apps/atm-bd-console/src`, including the enum matches whose
`assert_never` fallbacks make missing cases type errors. `tests/` is not included in the static type-check gate;
the test suite is validated by pytest at runtime. Ruff checks both `src` and `tests`.
The GitHub Actions console source type-check step uses the same scope.

Run the checks directly from `apps/atm-bd-console`:

```bash
uv run --frozen pytest -q
uv run --frozen --group dev ruff check src tests
uv run --frozen pyright src
```

## Installation and prerequisites

Install the package with `uv tool install atm-bd` (Python 3.11 or newer).
To install from source instead, use `uv tool install
"git+https://github.com/randlee/atm-bd-orchestration.git#subdirectory=apps/atm-bd-console"`.
The console and cron commands operate on a configured repository and require
the `atm`, `bd`, and `git` executables on `PATH`. The Status graph also uses
`mmdflux` when available.

Install the orchestration skills into a repository with
`uv tool install atm-bd --with atm-bd-orchestration`, then
`atm-bd install atm-bd-orchestration` from the repository root. It copies the
skills and agents, and copies the starter `.atm-bd/atm-bd-orchestration/config.yaml`
when the repository has none. The consuming-repository prerequisites are listed in the
[plugin README](https://github.com/randlee/atm-bd-orchestration/blob/main/plugins/atm-bd-orchestration/README.md#install).

The wheel bundles the skill tree with `skill-manifest.json`, the sc-sha of every
bundled file (`atm_bd_console.skill_integrity`).

## Before launching

- Run every command from the repository root. The root is the current
  directory; there is no walk up to the git root.
- `--phase` is required and must match `[a-z0-9]+`.
- `.atm.toml` must set `[atm] default_team`.
- `.atm-bd/atm-bd-orchestration/config.yaml`, copied by `atm-bd install atm-bd-orchestration`, is
  required by `console`, `cron`, and `snapshot`.
- Unless `--github off` is given, `gh` must be installed and authenticated.
  Nothing checks this up front; failures appear when `gh` runs.
- At startup the console (not cron) checks that the notification sender is a
  member of its team.

These commands send no assignments or notifications and can be used to check a
phase before going live:

- `atm-bd queues --phase <x> --all` lists ready and not-ready beads.
- `atm-bd snapshot --phase <x> --github off --no-fetch` always runs as a dry
  run, but takes the phase lock and writes the snapshot and journal files.
- `atm-bd show --phase <x>` prints the dashboard from a recent snapshot; it
  needs a prior `snapshot`, `cron`, or console tick.

## Launch settings

GitHub polling defaults to GraphQL every 600 seconds, with a minimum remaining
quota of 50 percent. Set `github_poll_interval` (seconds) and
`github_quota_threshold` (integer percent, 0–100) under `[console]` in
`.atm-bd/console.toml`, or override them with `--github-poll-interval` and
`--github-quota-threshold`. The status bar shows both settings. Each GitHub
request checks the applicable shared `gh api rate_limit` resource first. Below
the threshold it retains cached PRs and shows the local reset time; forced
refreshes obey the same limit. GitHub's quota endpoint can be stale, so a
rate-limit response also pauses requests until the reported reset. GraphQL
requests paginate through all PRs and check quota before every page.
The status bar shows the core and GraphQL quotas from the latest existing
quota response, the earliest reset in local time, and an age when the data
is older than the polling interval. A pause marker identifies a resource below
the threshold. Cron emits the same quota text in a JSONL `status` record;
`--md-table` remains table-only. Unavailable quota values appear as `?/?`.

Run `atm-bd console --phase bh` from the repository root. For one cron tick,
use `atm-bd cron --phase bh`; add `--dry-run` to preview actions.

`--github` defaults to `graphql` (`rest` and `off` are the alternatives).
`--interval` defaults to 60 seconds for the console (minimum 10) and to 900 for
cron. `[console]` in `.atm-bd/console.toml` may set `github`, `interval`,
`github_poll_interval`, and `github_quota_threshold`; command-line flags win,
and cron uses 900 unless `--interval` is given. `--no-fetch` skips the origin
fetch and the remote-ref read that follows it. `--dry-run` sends nothing and
does not advance the saved state, but still appends `dry_run` rows to
`actions.jsonl` and writes the snapshot.

The phase file `.atm-bd/phase-bh.toml` supplies the assignment identity and
template paths:

```toml
plan = "docs/plans/phase-bh.jsonl"
root = "atm-phase-bh"
integration_branch = "integrate/phase-bh"
lead = "solar"

[templates]
dev = ".claude/skills/atm-bd-orchestration/templates/dev-template.xml.j2"
fix = ".claude/skills/atm-bd-orchestration/templates/fix-assignment.xml.j2"
sanity = ".claude/skills/atm-bd-orchestration/templates/dev-sanity-template.xml.j2"
qa = ".claude/skills/atm-bd-orchestration/templates/qa-template.xml.j2"
plan_review = ".claude/skills/atm-bd-orchestration/templates/plan-review-template.xml.j2"
review = ".claude/skills/atm-bd-orchestration/templates/review-template.xml.j2"
```

All six purposes are required. Each value must name an existing file under
`.claude/skills/atm-bd-orchestration/templates`, relative to the repository
root. A leftover `dev_fix` key is ignored; any other unknown key is rejected.

`root` must end in `-phase-<phase>`. `plan` must name an existing file of
nonempty JSONL rows, `{"sprint": "<name>", "depends_on": ["<name>", ...]}`;
`depends_on` is optional. An optional `code_checkout` gives a relative path to
the code repository. That checkout, or the repository root when it is absent,
must be a git toplevel whose `origin` is a GitHub URL; this is checked even
with `--github off`.

`.claude/skills/atm-beads/scripts/phase-config init --phase <x> --lead <lead>`
creates the phase file with the six standard template paths. It needs the
config.yaml that `atm-bd install atm-bd-orchestration` copies and refuses to overwrite an existing file. It
does not create the plan JSONL or `.atm.toml`.

Missing, empty, unknown, or invalid settings produce `config_invalid` naming
the key before the console starts. A missing phase file, plan file, or
`plan`, `root`, or `integration_branch` key produces `not_found`; malformed
TOML or plan rows produce `parse_failed`. Console `--as` is removed; `lead` is read only from
the phase file, with no environment or repository YAML fallback. Each tick
reloads these phase settings. Team and QA recipients still come from
`.atm.toml` and `.atm-bd/atm-bd-orchestration/config.yaml`, respectively.

The console automatically assigns ready QA work using `templates.qa`. It
passes the configured path to `atm task assign --template` and the phase lead
to ATM's `--as`. It does not assign sanity work: with the shipped
`dev-sanity-template.xml.j2` it refuses (`config_invalid`, `close vars
unavailable`), because that assignment needs the close context only the dev's
close has. Sanity is assigned by the dev's close hook, `atm-task-close.py`, from
the close vars file the lead writes at dispatch (`close-vars.py <bead> --out
<path>`). The other purposes support orchestration workflows and do not enable
additional console dispatch kinds.

Plain notifications use `atm-bd@tool` by default, independently of the lead
used for assignments. The skill installer provisions the default tool identity.
To use another sender, set `tool_identity: "member@team"` in
`.atm-bd/atm-bd-orchestration/config.yaml` and provision that identity in ATM.
Environment variables and command-line flags do not select the sender; ATM
subprocess identity and team are set from the selected sender. Failed sends
remain visible in snapshot errors and cron error lines. Task assignments remain
local to the lead's team (cross-team assignments are tracked by atm-core #1870).

## Dispatch verification

Ready QA assignments require a successful merge check for their
branch and target. Missing results, missing targets, timeouts, and unsupported
git commands hold assignment with an actionable problem until verification
succeeds. The persisted merge states remain `clean` (verified), `conflict`, and
`error` (verification unavailable); a failed probe replaces any cached clean
result. PR and CI status never hold assignment.

Each tick with a ready assignment candidate refreshes origin before pinning a
commit. A fetch or remote-ref read failure appears in the snapshot and logs,
holds assignment, and clears eligible cached refs so recovery retries safely.
`--no-fetch` explicitly skips refresh and permits the saved remote refs, while
still requiring a successful current merge check.

## Operational events

The console owns one `sc-observability` logger for its repository for the life
of the process. All ticks reuse it, including stopped and failed ticks. Logs
live under `.atm-bd/atm-bd/logs/`; the console sink is disabled. Each
tick flushes admitted events before saving its snapshot. Logger construction,
event admission and flush failures appear in the snapshot's Errors section
and in headless error output. They do not change whether a dispatch succeeded.
After repairing a logger construction failure, restart the process to retry
initialization.

Each proposed assignment, send or batch has an `action` event containing
`effect`, `recipient`, all `task_ids`, `outcome`, and the complete typed delivery
`error` (or null). Outcomes are `sent`, `failed <error kind>`, and `dry_run`.
Dry runs never deliver an ATM effect. Events cover every action even when the
dashboard's recent-action list retains only five. A logging error means the
operational log may be incomplete; use the snapshot's delivery outcomes and
Errors section to investigate. Source reads and git fetch/merge probes record
their operation, outcome and typed error, with team, task IDs or branch context
where available. `hold` events record the task, recipient and hold reason;
they do not introduce additional dispatch rules.

The phase's `.atm-bd/atm-bd/<root>/actions.jsonl` is an append-only
journal. Assignment/send entries record attempts, followed by a `hold` entry
on failure; `dry_run` entries record previews. An attempt entry alone is not
proof of delivery. Operational `action` events carry the explicit outcome.

## Retention and rotation

The console does not enforce an age or size retention limit on either the
operational log directory or `actions.jsonl`. Both require operator-managed
rotation. Check their disk usage daily; archive at least weekly or when either
reaches 100 MiB. Keep compressed archives for 30 days unless the project's
audit policy requires longer. These are maintenance recommendations, not
automatic limits.

To rotate safely:

1. Pause cron launches and stop every console using the repository. Logs are
   shared across its phases, so stopping just one phase is insufficient.
2. Move the entire `logs/` directory and each phase's `actions.jsonl` to a
   timestamped archive outside the runtime directory. Compress the archive and
   expire archives older than the chosen retention window.
3. Leave `state.json`, `snapshot.json`, `merge.json`, `prs.json`, and lock files
   in place. They are current runtime data, not log archives.
4. Restart the consoles and resume cron. The logger recreates its directory;
   the next action recreates `actions.jsonl`. Check the next snapshot for
   logging or journal write errors.

Do not truncate or rename active logs while writers are running. A scheduled
rotation job must coordinate the same stop/archive/restart sequence.

The installer and host `python3` require Python 3.11: sc-compose 1.7.0 ships cp311 wheels only. [CPython 3.14 wheel request](https://github.com/randlee/sc-compose/issues/819).
