# atm-bd 0.25.39 prerelease — atm-bd-orchestration dogfood (fenix, 2026-12-17)

**Verdict: FAIL**

On orchestration's real phase, `verify` validates 0 of 49 beads and reports `phase bv: valid`.

## Inputs

- **atm-bd wheel:** `atm_bd-0.25.39-cp311-abi3-macosx_11_0_arm64.whl`, from tag `prerelease/v0.25.39`.
  - sha256 `0ae9a8ca7ad2166a1c49a25d73df690af5a7770e391d377ee1b8f5a6f116da19`, matching ab-lead's.
- **atm-bd-orchestration:** wheel built from #1091 head `e96377c0817c703faf17e3286af467a32234723a`.
- **Real phase:** atm-core phase `bv`. 49 live beads, read through `BEADS_DIR=/Users/randlee/github/atm-core/.beads` under the real HOME.
  - Nothing was installed under the real HOME.
  - `~/.claude/settings.json` has the same md5 before and after.
- **Worktree:** `/Users/randlee/github/atm-core-worktrees/dogfood/atm-bd-0-25-39`, a scratch worktree off develop `3c523e033`. It is never pushed.

## Runs (raw)

1. **`atm-bd verify --phase <x>` on all 14 atm-core phase files, unmodified.**
   - Every run: rc=1 `PHASE_CONFIG_INVALID: ... missing required field phase-lead`.
   - 0.25.34, 0.25.35 and 0.25.37 behave identically, so this is not a 0.25.39 regression.
   - atm-core's phase files use the old format (`lead`, `[templates]`, `code_checkout`). Migrating them is step c.
2. **`lead` renamed to `phase-lead` only.**
   - rc=1 `PHASE_CONFIG_INVALID: unknown field 'templates'` (bv) and `unknown field 'code_checkout'` (bt, bs).
3. **Current-format bv config in the scratch worktree.**
   - The config holds `phase`, `team`, `phase-lead`, `plan`, `root`, `integration_branch` and `[plugin] profile = "atm-bd-orchestration"`.
   - `atm-bd verify --phase bv` gives rc=0 `phase bv: valid`.
4. **Planted errors, run through verify's own `cli._validate_bead_models` on the 49 live bv beads.**
   - Planted: `difficulty=medium`, a missing `id`, an unknown key, and empty `reviewers_round1`. All 4 PASS.
   - Root forced open: still all PASS.
5. **`models.beads.validate_phase` directly.**

   | Case | Result |
   |---|---|
   | Valid beads with root-prefixed ids | `[]` |
   | `difficulty=medium`, id `atm-phase-bv.1` | refused: "Input should be 'hard', 'normal' or 'fast'" (correct) |
   | `difficulty=medium`, id `atm-bv-1` (atm-core style) | `[]` (skipped) |
   | Missing id, root given | `[]` (skipped) |
   | Missing id, no root | refused: "id: Field required; provide the bead id" |
   | Unknown key | kept, `[]` (correct) |

## Findings

1. **Silent pass on beads outside the root prefix (FAIL).**
   - `validate_phase` skips every bead whose id doesn't start with `<root>.` or `<root>-`. Source: `models/beads.py` `validate_phase`, the `startswith((root + ".", root + "-"))` filter.
   - atm-core's bv beads are `atm-bv-1...` under root `atm-phase-bv`, so 0 of 49 are checked, yet verify prints `valid`.
   - **Fix:** verify reports the beads it selected and refuses, with the remedy, when zero non-root beads are selected or when beads carry the phase label/metadata.phase but sit outside the prefix.
2. **Missing id is skipped when root is set (FAIL against signed §5, "a bead with no id is refused").**
   - `str(bead.get("id",""))` is "", which fails the prefix test, so the bead is skipped before `problems()` runs.
   - **Fix:** check for a missing id before the prefix filter.
3. **A closed root returns early.**
   - `_validate_bead_models` returns `[]` when the root bead is closed, so a finished phase is never checked.
   - This is by design for finished phases, but it means the real-phase dogfood needs an open phase. All 14 atm-core phases are closed or stale-format.
4. **Not a defect, noted.**
   - The orchestration profile declares no `bead_models`, so only the base models run.
   - Orchestration's subclasses (including `reviewers_round1`) aren't wired into atm-bd yet; that is orchestration's own follow-up.

## Verified / not verified

- **Verified:** wheel checksum; base-model value set; unknown-key retention; prefix-filter behaviour; missing-id behaviour; settings.json unchanged.
- **Not verified:**
  - `start`, hooks and cron on a live open phase, because none exists in atm-core in the current config format;
  - hexide-bd's shapes.
