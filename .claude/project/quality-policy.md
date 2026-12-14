# Repository Quality Policy

This file contains repository-specific QA policy for randlee/atm-bd-orchestration.
Reusable agents and skills read this file rather than embedding repository
names, commands or exceptions in their own prompts. It is per repository, not
per profile.

## Repository Baseline

- Default comparison branch: `develop`
- Requirements index: `docs/requirements/README.md`; one file per role or
  component in `docs/requirements/`
- Architecture index: none; the repository has no ADRs
- Project plan: none; phase plans are in `docs/plans/` or in beads
- Package policy: `plugins/atm-bd-orchestration/skills/atm-bd-orchestration/package-policy.md`
  is read before this file, and its mandatory rules win where this file says
  less

## Reviewer Policy

- Issue and fix PRs (`issue-qa-template`): round 1 runs one reviewer for the
  PR; fix rounds re-run that same reviewer on the new head
- No ceremony screen, `flaky-test-qa` or `blastr` has run on this
  repository's issue QA rounds to date
- Every QA round requires an open PR; the rendered report is posted to it

## Validation Policy

- Lint: `just lint` (ruff on `atm_bd_console` and `tests/console`, then
  pyright)
- Tests: `just test` (console tests, `.github/scripts/tests`, the generated
  manifest check, and the package tests against an embedded `bd`)
- CI: `.github/workflows/tests.yml`, with the `console` jobs on Python 3.11 and
  3.14 and `package-tests` on ubuntu-latest and macos-latest

## Plan Naming

| Thing | Form | Example |
|---|---|---|
| Phase id | lower case letters in order: a, b, c ... z, aa, ab ...; earlier phases keep their names | `a`, `bh` |
| Plan directory | `docs/plans/phase-<phase>/` | `docs/plans/phase-a/` |
| Sprint doc | `<phase>-<n>-<slug>.md` | `a-1-skill.md` |
| Phase branch | `integrate/phase-<phase>`, cut from `develop` | `integrate/phase-bt` |
| Sprint branch | `sprint/<phase>-<n>-<slug>` | `sprint/bh-1-contract` |
| Fix layer | `fix/<phase>-<n>-<slug>` | `fix/bh-1-qa-r1` |

## Governed Interfaces

None declared.

## Repository Exceptions

None.
