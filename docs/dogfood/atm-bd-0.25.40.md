# atm-bd 0.25.40 prerelease — atm-bd-orchestration dogfood (fenix, 2026-12-17)

**Verdict: PASS**

Both 0.25.39 FAIL findings are fixed. One non-blocking observation is at the end.

## Inputs

- **atm-bd wheel:** `atm_bd-0.25.40-cp311-abi3-macosx_11_0_arm64.whl`, from tag `prerelease/v0.25.40` (f7bd7333).
  - sha256 `21af6fdc613088455921c8fde3f2340d6814f020ae787e14487c463ce144de44`, matching ab-lead's.
- **atm-bd-orchestration:** wheel built from #1091 head `e96377c0817c703faf17e3286af467a32234723a`.
- **Real phase:** atm-core `bv`. 49 live beads: 17 under the root prefix `atm-phase-bv`, 0 of them open.
  - Read-only via `BEADS_DIR=/Users/randlee/github/atm-core/.beads`, the method arch-ai approved.
  - Nothing was installed under the real HOME; `~/.claude/settings.json` has the same md5 before and after.
- **Worktree:** the scratch worktree `atm-core-worktrees/dogfood/atm-bd-0-25-39`, with a current-format `phase-bv.toml` (atm-core's own phase files need the step c migration). It is never pushed.

## Runs (raw)

1. **`atm-bd verify --phase bv`:** rc=0 `phase bv: valid`.
   - The root `atm-phase-bv` is closed, so the early return applies (ruling E, by design).
2. **Verify's own `cli._validate_bead_models`, on the live beads with the root forced open:**

   | Case | Result |
   |---|---|
   | Live beads | PASS. stderr: "Selected 17 non-root beads under atm-phase-bv" plus 31× "PLAN WARNING: <id>: phase bead outside prefix; re-pour under atm-phase-bv" |
   | `difficulty=medium` on a selected bead (`atm-phase-bv.stack`) | REFUSED: `PHASE_BEADS_INVALID: atm-phase-bv.stack: metadata.difficulty: Input should be 'hard', 'normal' or 'fast'` |
   | One bead's `id` removed | REFUSED: `PHASE_BEADS_INVALID: ?: id: Field required; provide the bead id` (signed §5) |

3. **Zero beads under the prefix** (root `atm-phase-zz` open, plus one `atm-zz-1` bead):
   - REFUSED: `PHASE_BEADS_INVALID: atm-phase-zz: no non-root beads selected; re-pour beads under the phase prefix`.

## 0.25.39 findings

1. **Silent pass on beads outside the prefix:** FIXED. Verify prints the selected count, warns on each bead outside the prefix, and refuses when zero are selected.
2. **A bead with no id skipped when root is set:** FIXED. It is now refused.
3. **Closed root returns early:** by design (ruling E). Unchanged.

## Observation (non-blocking)

- With a closed root, `verify` prints only `phase bv: valid`. It gives no selected count and no hint that it checked nothing.
- A one-line "root closed; beads not checked" would make that visible.
- This is a suggestion only; it does not block stable.

## Verified / not verified

- **Verified:** the checksum, and all of the cases above on real bead data.
- **Not verified:**
  - an open real phase end to end (`start`, hooks, cron), because atm-core has none in the current config format;
  - orchestration's own subclasses, which are not declared in its profile.toml yet.
